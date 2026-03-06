"""
AgriAI - Service de données pour tout le Sénégal
=================================================
Sources :
  - Météo / nuages : Open-Meteo (ECMWF IFS, assimile Meteosat/MSG)
  - NDVI           : NASA MODIS MOD13Q1 250m, ORNL REST API (sans clé)
  - Couverture nuageuse : estimateur proxy FFT ou modèle U-Net TF sur vraie image

Modes de traitement nuageux (processing_mode) :
  "real_model"  — Vraie image Sentinel-2 + modèle U-Net TF → segmentation réelle.
                  Prérequis : COPERNICUS_USER + COPERNICUS_PASSWORD + TensorFlow.
  "simulated"   — Estimateur proxy FFT calibré sur mesure météo Open-Meteo.
                  PAS une vraie segmentation satellite.
  "unavailable" — TF absent et pas de fallback possible (normalement jamais atteint).

Activation du mode real_model :
  1. Créer un compte sur https://dataspace.copernicus.eu/
  2. export COPERNICUS_USER=... COPERNICUS_PASSWORD=...
  3. pip install tensorflow Pillow
  4. Redémarrer → les images Sentinel-2 sont téléchargées et le U-Net tourne.

Chargement asynchrone dans un thread de fond.
Frontend poll /senegal/status ou utilise le SSE /senegal/stream.

TODO (priorité haute) :
  - Charger des poids U-Net pré-entraînés depuis models/unet_weights.h5 si présents.
    Actuellement CloudPredictor initialise un modèle aléatoire si pas de poids.
"""

import json
import logging
import os
import sys
import threading
import time
import numpy as np
import requests
from datetime import datetime
from typing import Dict, List, Optional, Any

from cache_store import CacheStore
from image_fetcher import SentinelImageFetcher

logger = logging.getLogger("satellite")

PIPELINE_VERSION = "2.2.0"

# ── Grille complète du Sénégal — 21 points, 14 régions ───────────────────────
SENEGAL_GRID: List[Dict] = [
    {"id": "dakar",        "name": "Dakar",        "region": "Dakar",        "lat": 14.6925, "lon": -17.4467},
    {"id": "thies",        "name": "Thiès",         "region": "Thiès",        "lat": 14.7954, "lon": -16.9281},
    {"id": "mbour",        "name": "Mbour",          "region": "Thiès",        "lat": 14.4156, "lon": -16.9567},
    {"id": "diourbel",     "name": "Diourbel",      "region": "Diourbel",     "lat": 14.6556, "lon": -16.2310},
    {"id": "touba",        "name": "Touba",          "region": "Diourbel",     "lat": 14.8653, "lon": -15.8828},
    {"id": "fatick",       "name": "Fatick",         "region": "Fatick",       "lat": 14.3333, "lon": -16.4167},
    {"id": "kaolack",      "name": "Kaolack",        "region": "Kaolack",      "lat": 14.1652, "lon": -16.0726},
    {"id": "kaffrine",     "name": "Kaffrine",       "region": "Kaffrine",     "lat": 14.1058, "lon": -15.5510},
    {"id": "saint-louis",  "name": "Saint-Louis",    "region": "Saint-Louis",  "lat": 16.0179, "lon": -16.4896},
    {"id": "richard-toll", "name": "Richard-Toll",   "region": "Saint-Louis",  "lat": 16.4626, "lon": -15.7027},
    {"id": "podor",        "name": "Podor",           "region": "Saint-Louis",  "lat": 16.6502, "lon": -14.9607},
    {"id": "louga",        "name": "Louga",           "region": "Louga",        "lat": 15.6194, "lon": -16.2249},
    {"id": "linguere",     "name": "Linguère",        "region": "Louga",        "lat": 15.3967, "lon": -15.1157},
    {"id": "matam",        "name": "Matam",           "region": "Matam",        "lat": 15.6559, "lon": -13.2553},
    {"id": "bakel",        "name": "Bakel",           "region": "Matam",        "lat": 14.9059, "lon": -12.4584},
    {"id": "tambacounda",  "name": "Tambacounda",     "region": "Tambacounda",  "lat": 13.7707, "lon": -13.6673},
    {"id": "kedougou",     "name": "Kédougou",        "region": "Kédougou",     "lat": 12.5557, "lon": -12.1748},
    {"id": "kolda",        "name": "Kolda",           "region": "Kolda",        "lat": 12.8951, "lon": -14.9506},
    {"id": "velingara",    "name": "Vélingara",       "region": "Kolda",        "lat": 13.1534, "lon": -14.1108},
    {"id": "sedhiou",      "name": "Sédhiou",         "region": "Sédhiou",      "lat": 12.7092, "lon": -15.5567},
    {"id": "ziguinchor",   "name": "Ziguinchor",      "region": "Ziguinchor",   "lat": 12.5605, "lon": -16.2719},
]

# NDVI climatologique (fallback si MODIS indisponible) — saisons sèche/humide
_NDVI_DRY = {
    "dakar": 0.08, "thies": 0.12, "mbour": 0.15,
    "diourbel": 0.10, "touba": 0.10, "fatick": 0.14,
    "kaolack": 0.13, "kaffrine": 0.14,
    "saint-louis": 0.18, "richard-toll": 0.30, "podor": 0.12,
    "louga": 0.08, "linguere": 0.07,
    "matam": 0.12, "bakel": 0.10,
    "tambacounda": 0.18, "kedougou": 0.40,
    "kolda": 0.35, "velingara": 0.30,
    "sedhiou": 0.38, "ziguinchor": 0.45,
}
_NDVI_WET = {
    "dakar": 0.18, "thies": 0.30, "mbour": 0.32,
    "diourbel": 0.28, "touba": 0.25, "fatick": 0.35,
    "kaolack": 0.38, "kaffrine": 0.40,
    "saint-louis": 0.32, "richard-toll": 0.55, "podor": 0.28,
    "louga": 0.20, "linguere": 0.22,
    "matam": 0.35, "bakel": 0.30,
    "tambacounda": 0.50, "kedougou": 0.70,
    "kolda": 0.62, "velingara": 0.55,
    "sedhiou": 0.65, "ziguinchor": 0.72,
}

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Chemin SQLite pour le cache (remplace l'ancien JSON)
_CACHE_DB_PATH = os.path.join(os.getenv("DATA_DIR", "/tmp"), "senegal_satellite.db")
_cache = CacheStore(_CACHE_DB_PATH)

# Chemin des poids U-Net pré-entraînés (si disponibles)
_UNET_WEIGHTS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "models", "unet_weights.h5",
)

CACHE_TTL_WX   = 1800   # 30 min
CACHE_TTL_NDVI = 86400  # 24 h

# ── État de chargement (thread-safe) ─────────────────────────────────────────
_lock  = threading.Lock()
_state: Dict[str, Any] = {
    "status":           "idle",
    "progress":         0,
    "step":             "En attente",
    "step_index":       0,
    "total_steps":      0,
    "log":              [],
    "data":             [],
    "error":            None,
    "started_at":       None,
    "done_at":          None,
    "model_status":     {
        "mode":            "unavailable",
        "tf_available":    False,
        "real_images":     False,
        "weights_loaded":  False,
        "note":            "Non initialisé",
    },
    "pipeline_version": PIPELINE_VERSION,
}
_loading_thread: Optional[threading.Thread] = None


def get_state() -> Dict[str, Any]:
    with _lock:
        return dict(_state)


def get_model_status() -> dict:
    """Retourne l'état actuel du modèle de traitement nuageux."""
    with _lock:
        return dict(_state.get("model_status", {}))


def _upd(**kw):
    with _lock:
        _state.update(kw)


def _log(msg: str, progress: int, step_index: int = None):
    ts = datetime.utcnow().strftime("%H:%M:%S")
    with _lock:
        _state["step"]     = msg
        _state["progress"] = progress
        if step_index is not None:
            _state["step_index"] = step_index
        _state["log"].append({"ts": ts, "msg": msg, "pct": progress})
    logger.info("[%3d%%] %s", progress, msg)
    print(f"[satellite] {ts} [{progress:3d}%] {msg}", flush=True)


# ── Estimateur proxy FFT ──────────────────────────────────────────────────────
def _cloud_proxy_fft_estimator(cloud_pct: float, point_id: str) -> dict:
    """
    Estimateur proxy de couverture nuageuse basé sur bruit gaussien + filtre FFT.

    IMPORTANT — Ce n'est PAS une segmentation satellite réelle :
    - La donnée d'entrée (cloud_pct) vient d'Open-Meteo (mesure météo agrégée).
    - Le masque généré est un proxy visuel, pas une analyse d'image satellite.
    - processing_mode = "simulated"
    """
    size  = 32
    seed  = hash(point_id) % (2**31)
    rng   = np.random.default_rng(seed=seed)
    noise = rng.standard_normal((size, size)).astype(np.float32)

    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    sigma    = 3.5
    kernel   = np.exp(-2 * np.pi**2 * sigma**2 * (fy**2 + fx**2))
    smoothed = np.real(np.fft.ifft2(np.fft.fft2(noise) * kernel))

    mn, mx   = smoothed.min(), smoothed.max()
    smoothed = (smoothed - mn) / (mx - mn + 1e-8)

    target    = np.clip(cloud_pct / 100.0, 0.0, 1.0)
    threshold = float(np.percentile(smoothed, (1.0 - target) * 100))
    mask      = (smoothed >= threshold).astype(np.float32)
    actual    = float(mask.mean() * 100)

    if actual < 10:
        cat, fav = "Ciel dégagé",          True
    elif actual < 30:
        cat, fav = "Faiblement nuageux",    True
    elif actual < 60:
        cat, fav = "Partiellement nuageux", True
    elif actual < 80:
        cat, fav = "Très nuageux",          False
    else:
        cat, fav = "Couvert",               False

    return {
        "cloud_cover":     round(actual, 1),
        "category":        cat,
        "favorable":       fav,
        "mask_size":       f"{size}×{size}",
        "source":          "Open-Meteo (mesure météo agrégée)",
        "processing_mode": "simulated",
        "confidence":      0.70,
        "model_note": (
            "Estimation basée sur la mesure météo Open-Meteo. "
            "Le masque spatial est un proxy visuel (FFT), pas une segmentation satellite."
        ),
        "measured":        round(cloud_pct, 1),
    }


def _predict_from_real_image(
    image: np.ndarray, cloud_pct: float, point_id: str
) -> Optional[dict]:
    """
    Utilise le modèle U-Net TF avec une vraie image satellite Sentinel-2.
    processing_mode = "real_model"

    Tente de charger des poids pré-entraînés depuis models/unet_weights.h5
    si le fichier existe. Sinon, utilise le modèle non-entraîné (aléatoire).

    TODO : charger des poids réellement entraînés sur un dataset de cloud masks
    (ex. 38-Cloud dataset, CloudSEN12) pour obtenir des prédictions utiles.
    """
    try:
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"
        ))
        sys.path.insert(0, "/app/models")
        from unet import CloudPredictor  # type: ignore

        # Tenter de charger des poids pré-entraînés si disponibles
        weights_loaded = False
        predictor      = CloudPredictor()
        if os.path.exists(_UNET_WEIGHTS_PATH):
            try:
                predictor.load_model(_UNET_WEIGHTS_PATH)
                weights_loaded = True
                logger.info("Poids U-Net pré-entraînés chargés: %s", _UNET_WEIGHTS_PATH)
            except Exception as e:
                logger.warning(
                    "Échec chargement poids %s: %s — modèle aléatoire", _UNET_WEIGHTS_PATH, e
                )
        else:
            logger.info(
                "Poids U-Net non trouvés (%s) — modèle aléatoire utilisé. "
                "Pour de vraies prédictions, entraîner le modèle (voir models/unet.py).",
                _UNET_WEIGHTS_PATH,
            )

        result = predictor.predict_from_array(image)
        result["processing_mode"] = "real_model"
        result["source"]          = "Sentinel-2 L2A (Copernicus Data Space)"
        result["measured"]        = cloud_pct
        result["weights_loaded"]  = weights_loaded
        result["confidence"]      = 0.85 if weights_loaded else 0.40
        result["model_note"] = (
            "Vraie image Sentinel-2 L2A analysée par le modèle U-Net TF."
            if weights_loaded else
            "Vraie image Sentinel-2 mais modèle sans poids entraînés (résultat peu fiable). "
            "Voir TODO dans satellite.py pour entraîner le modèle."
        )
        logger.info(
            "real_model actif pour %s (weights_loaded=%s confidence=%.2f)",
            point_id, weights_loaded, result["confidence"],
        )
        return result

    except ImportError:
        logger.warning(
            "TensorFlow non disponible pour real_model de %s — fallback", point_id
        )
        return None
    except Exception as e:
        logger.warning("Erreur real_model pour %s: %s — fallback", point_id, e)
        return None


def _try_real_cloud_model(cloud_pct: float, point_id: str) -> Optional[dict]:
    """
    Tente le modèle U-Net TF avec une IMAGE SYNTHÉTIQUE (pas de vraie image).
    processing_mode = "simulated" (entrée non réelle).
    Retourne None si TF indisponible.

    Note : ce chemin est emprunté quand TF est disponible mais que
    SentinelImageFetcher n'est pas configuré ou n'a pas trouvé d'image.
    """
    try:
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"
        ))
        sys.path.insert(0, "/app/models")
        from unet import CloudPredictor  # type: ignore

        size  = 64
        seed  = hash(point_id) % (2**31)
        rng   = np.random.default_rng(seed=seed)
        img   = rng.uniform(0, 1, (size, size, 3)).astype(np.float32)
        target = np.clip(cloud_pct / 100.0, 0.0, 1.0)
        img    = img * target + (img - img.mean()) * 0.2
        img    = np.clip(img, 0, 1)

        predictor = CloudPredictor()
        result    = predictor.predict_from_array(img)
        result["processing_mode"] = "simulated"
        result["source"]          = "Modèle U-Net TF (entrée synthétique)"
        result["measured"]        = cloud_pct
        result["confidence"]      = 0.50
        result["model_note"] = (
            "Modèle U-Net TF disponible mais entrée synthétique (pas de vraie image). "
            "Configurer COPERNICUS_USER/PASSWORD pour activer le mode real_model."
        )
        return result

    except ImportError:
        logger.warning(
            "TensorFlow absent pour %s — estimateur proxy FFT utilisé. "
            "Installer TF + fournir images Sentinel-2 pour le mode real_model.",
            point_id,
        )
        return None
    except Exception as e:
        logger.warning("Erreur modèle TF pour %s: %s — fallback proxy FFT", point_id, e)
        return None


def estimate_cloud_cover(
    cloud_pct: float,
    point_id: str,
    real_image: Optional[np.ndarray] = None,
) -> dict:
    """
    Estime la couverture nuageuse pour un point.

    Ordre de résolution :
      1. real_image fournie → modèle U-Net TF → processing_mode = "real_model"
      2. Pas d'image réelle, TF disponible → modèle synthétique → "simulated"
      3. TF absent → estimateur proxy FFT → "simulated"
    """
    if real_image is not None:
        result = _predict_from_real_image(real_image, cloud_pct, point_id)
        if result is not None:
            return result
        # TF indisponible malgré une vraie image → FFT proxy
        logger.warning(
            "Image réelle fournie pour %s mais U-Net TF indisponible — proxy FFT utilisé",
            point_id,
        )

    tf_result = _try_real_cloud_model(cloud_pct, point_id)
    if tf_result is not None:
        return tf_result

    return _cloud_proxy_fft_estimator(cloud_pct, point_id)


# ── Score agricole ────────────────────────────────────────────────────────────
def compute_agri_score(weather: dict, ndvi: float) -> dict:
    temp  = float(weather.get("temperature",   20) or 20)
    hum   = float(weather.get("humidity",      50) or 50)
    rain  = float(weather.get("precipitation",  0) or  0)
    cloud = float(weather.get("cloud_cover",   50) or 50)

    t_s = 100 if 25 <= temp <= 32 else (70 if 20 <= temp < 25 or 32 < temp <= 36 else (20 if temp > 38 else 40))
    h_s = 100 if 50 <= hum  <= 80 else (70 if 40 <= hum  < 50  or 80 < hum  <= 90 else (10 if hum < 30 else 50))
    r_s = 100 if rain > 5 else (70 if rain > 1 else 40)
    c_s = max(0, 100 - int(cloud))
    n_s = 100 if ndvi >= 0.5 else (75 if ndvi >= 0.3 else (50 if ndvi >= 0.1 else 25))

    score = round(t_s * 0.25 + h_s * 0.25 + r_s * 0.20 + c_s * 0.15 + n_s * 0.15)

    if   score >= 80: label, advice = "Excellent", "Conditions idéales — bon moment pour planter"
    elif score >= 60: label, advice = "Bon",       "Bonnes conditions — surveiller la météo"
    elif score >= 40: label, advice = "Moyen",     "Conditions acceptables — envisager l'irrigation"
    else:             label, advice = "Difficile", "Conditions défavorables — attendre avant de semer"

    return {
        "score":     score,
        "label":     label,
        "advice":    advice,
        "breakdown": {
            "temperature": t_s, "humidity": h_s,
            "rain": r_s, "clouds": c_s, "ndvi": n_s,
        },
    }


def _build_data_quality(
    weather: dict,
    ndvi_source: str,
    cloud_result: dict,
    weather_error: bool = False,
) -> dict:
    """Construit les flags de qualité des données pour un point."""
    flags = []

    if weather_error or not any(v is not None for v in weather.values()):
        flags.append("missing_weather")

    if ndvi_source == "climatological":
        flags.append("interpolated_ndvi")

    if cloud_result.get("processing_mode") == "simulated":
        flags.append("simulated_cloud")

    if cloud_result.get("confidence", 1.0) < 0.6:
        flags.append("low_cloud_confidence")

    if cloud_result.get("processing_mode") == "real_model" and not cloud_result.get("weights_loaded"):
        flags.append("untrained_model_weights")

    return {
        "flags":      flags,
        "has_issues": len(flags) > 0,
    }


# ── Météo Open-Meteo ──────────────────────────────────────────────────────────
def _fetch_weather_grid_raw() -> Dict[str, dict]:
    lats = ",".join(str(p["lat"]) for p in SENEGAL_GRID)
    lons = ",".join(str(p["lon"]) for p in SENEGAL_GRID)
    params = {
        "latitude":  lats, "longitude": lons,
        "current":   "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,weather_code,wind_speed_10m",
        "timezone":  "Africa/Dakar",
    }
    resp = requests.get(OPEN_METEO_URL, params=params, timeout=20)
    resp.raise_for_status()
    raw = resp.json()
    if not isinstance(raw, list):
        raw = [raw]
    result: Dict[str, dict] = {}
    for i, pt in enumerate(SENEGAL_GRID):
        cur = raw[i].get("current", {}) if i < len(raw) else {}
        result[pt["id"]] = {
            "temperature":   cur.get("temperature_2m"),
            "humidity":      cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover":   cur.get("cloud_cover"),
            "weather_code":  cur.get("weather_code"),
            "wind_speed":    cur.get("wind_speed_10m"),
        }
    return result


# ── NDVI MODIS ────────────────────────────────────────────────────────────────
def _ndvi_seasonal(point_id: str) -> float:
    month = datetime.utcnow().month
    table = _NDVI_WET if 7 <= month <= 10 else _NDVI_DRY
    return table.get(point_id, 0.20)


def _modis_date() -> str:
    today = datetime.utcnow()
    doy   = today.timetuple().tm_yday
    comp  = ((doy - 1) // 16) * 16 + 1
    return f"A{today.year}{comp:03d}"


def _fetch_ndvi_one(lat: float, lon: float, timeout: float = 4.0) -> Optional[float]:
    date_str = _modis_date()
    url = (
        f"https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset"
        f"?latitude={lat}&longitude={lon}"
        f"&startDate={date_str}&endDate={date_str}"
        f"&kmAboveBelow=0&kmLeftRight=0"
    )
    try:
        resp = requests.get(url, timeout=timeout)
        if resp.status_code != 200:
            return None
        subset = resp.json().get("subset", [])
        if subset and subset[0].get("data"):
            raw  = subset[0]["data"][0]
            ndvi = raw / 10000.0
            if -0.2 <= ndvi <= 1.0:
                return round(ndvi, 3)
    except Exception:
        pass
    return None


# ── Chargement complet en thread de fond ─────────────────────────────────────
def _run_loading():
    """
    Thread de fond : météo → NDVI → [Sentinel-2] → estimation nuageuse → score.

    Étapes :
      1/4 : Météo Open-Meteo (21 points, cache 30 min)
      2/4 : NDVI NASA MODIS (21 points, cache 24 h, fallback climatologique)
      2.5 : Images Sentinel-2 si COPERNICUS_USER/PASSWORD définis
      3/4 : Estimation couverture nuageuse (real_model ou simulated)
      4/4 : Score agricole + assemblage final
    """
    total = len(SENEGAL_GRID)

    # ── Vérifications de disponibilité ────────────────────────────────────────
    tf_available = False
    try:
        import tensorflow  # noqa: F401
        tf_available = True
        logger.info("TensorFlow disponible")
    except ImportError:
        logger.info("TensorFlow absent — estimateur proxy FFT sera utilisé")

    fetcher       = SentinelImageFetcher()
    sentinel_configured = fetcher.is_configured()
    weights_exist = os.path.exists(_UNET_WEIGHTS_PATH)

    if sentinel_configured:
        logger.info("SentinelImageFetcher configuré — téléchargement Sentinel-2 actif")
    else:
        logger.info(
            "SentinelImageFetcher non configuré "
            "(COPERNICUS_USER/PASSWORD absents) — mode simulated"
        )

    if weights_exist:
        logger.info("Poids U-Net pré-entraînés trouvés: %s", _UNET_WEIGHTS_PATH)
    else:
        logger.info("Poids U-Net non trouvés (%s)", _UNET_WEIGHTS_PATH)

    _upd(
        status="loading", progress=0, step_index=0, total_steps=4 + total,
        log=[], data=[], error=None,
        started_at=datetime.utcnow().isoformat() + "Z",
        pipeline_version=PIPELINE_VERSION,
        model_status={
            "mode":            "unavailable",
            "tf_available":    tf_available,
            "real_images":     False,
            "weights_loaded":  False,
            "sentinel_configured": sentinel_configured,
            "note":            "Chargement en cours...",
        },
    )

    # ── Étape 1 : Météo ───────────────────────────────────────────────────────
    _log("Étape 1/4 — Récupération météo Open-Meteo (21 points)...", 5, 1)
    weather_error = False
    try:
        cached_wx = _cache.get("weather", ttl=CACHE_TTL_WX)
        if cached_wx is not None:
            weather_grid = cached_wx
            _log("Étape 1/4 — Météo depuis cache ✓", 10, 1)
        else:
            weather_grid = _fetch_weather_grid_raw()
            _cache.set("weather", weather_grid, ttl=CACHE_TTL_WX, source="open-meteo", version=PIPELINE_VERSION)
            _log("Étape 1/4 — Météo Open-Meteo reçue ✓ (21 points)", 10, 1)
    except Exception as e:
        logger.warning("Météo Open-Meteo inaccessible: %s", e)
        _log(f"Étape 1/4 — Météo : erreur ({e}), données par défaut", 10, 1)
        weather_grid  = {p["id"]: {} for p in SENEGAL_GRID}
        weather_error = True

    # ── Étape 2 : NDVI NASA MODIS ─────────────────────────────────────────────
    _log("Étape 2/4 — NDVI satellite NASA MODIS (MOD13Q1 250m)...", 12, 2)
    ndvi_grid:        Dict[str, float] = {}
    ndvi_source_grid: Dict[str, str]   = {}

    cached_ndvi = _cache.get("ndvi", ttl=CACHE_TTL_NDVI)
    if cached_ndvi is not None:
        ndvi_grid        = cached_ndvi
        ndvi_source_grid = {pt["id"]: "cache" for pt in SENEGAL_GRID}
        _log("Étape 2/4 — NDVI depuis cache ✓", 40, 2)
    else:
        modis_ok = modis_fb = 0
        for idx, pt in enumerate(SENEGAL_GRID):
            pct = 12 + int((idx / total) * 28)
            _log(f"Étape 2/4 — NDVI MODIS : {pt['name']} ({idx + 1}/{total})", pct, 2)
            ndvi = _fetch_ndvi_one(pt["lat"], pt["lon"], timeout=4.0)
            if ndvi is not None:
                ndvi_grid[pt["id"]]        = ndvi
                ndvi_source_grid[pt["id"]] = "modis"
                modis_ok += 1
            else:
                ndvi_grid[pt["id"]]        = _ndvi_seasonal(pt["id"])
                ndvi_source_grid[pt["id"]] = "climatological"
                modis_fb += 1
            time.sleep(0.15)

        _cache.set("ndvi", ndvi_grid, ttl=CACHE_TTL_NDVI, source="nasa-modis", version=PIPELINE_VERSION)
        _log(f"Étape 2/4 — NDVI terminé ✓ (MODIS:{modis_ok} / fallback:{modis_fb})", 40, 2)

    # ── Étape 2.5 : Images Sentinel-2 (si configuré) ──────────────────────────
    sentinel_images: Dict[str, Optional[np.ndarray]] = {}
    if sentinel_configured and tf_available:
        _log("Étape 2.5 — Images Sentinel-2 (Copernicus Data Space)...", 41, 2)
        fetched_ok = 0
        for idx, pt in enumerate(SENEGAL_GRID):
            img = fetcher.fetch_for_point(pt["lat"], pt["lon"])
            sentinel_images[pt["id"]] = img
            if img is not None:
                fetched_ok += 1
        _log(
            f"Étape 2.5 — Sentinel-2 : {fetched_ok}/{total} images disponibles",
            42, 3,
        )
    else:
        for pt in SENEGAL_GRID:
            sentinel_images[pt["id"]] = None
        reason = (
            "TensorFlow absent" if not tf_available
            else "COPERNICUS_USER/PASSWORD non définis"
        )
        logger.info("Étape 2.5 ignorée (%s) — mode simulated", reason)

    has_real_images = any(img is not None for img in sentinel_images.values())

    # ── Étape 3 : Estimation nuageuse ─────────────────────────────────────────
    mode_desc = "Sentinel-2 + U-Net" if has_real_images else ("U-Net TF synthétique" if tf_available else "proxy FFT")
    _log(f"Étape 3/4 — Estimation nuageuse ({mode_desc})...", 42, 3)

    cloud_results: Dict[str, dict] = {}
    for idx, pt in enumerate(SENEGAL_GRID):
        pct = 42 + int((idx / total) * 28)
        _log(f"Étape 3/4 — Nuages : {pt['name']} ({idx + 1}/{total})", pct, 3)
        w         = weather_grid.get(pt["id"], {})
        cloud_pct = float(w.get("cloud_cover") or 0)
        real_img  = sentinel_images.get(pt["id"])
        cloud_results[pt["id"]] = estimate_cloud_cover(cloud_pct, pt["id"], real_image=real_img)

    _log("Étape 3/4 — Estimation nuageuse terminée ✓", 70, 3)

    # ── Mise à jour du model_status ───────────────────────────────────────────
    real_count = sum(
        1 for r in cloud_results.values()
        if r.get("processing_mode") == "real_model"
    )
    weights_used = any(
        r.get("weights_loaded", False) for r in cloud_results.values()
    )

    if real_count > 0:
        ms_mode = "real_model"
        ms_note = (
            f"Vraie segmentation satellite U-Net ({real_count}/{total} points) "
            + ("avec poids entraînés." if weights_used else "— poids non entraînés (résultats approximatifs).")
        )
    elif tf_available:
        ms_mode = "simulated"
        ms_note = (
            "TF disponible mais images Sentinel-2 non configurées. "
            "Définir COPERNICUS_USER/PASSWORD pour le mode real_model."
        )
    else:
        ms_mode = "simulated"
        ms_note = (
            "Estimateur proxy FFT — TensorFlow absent. "
            "Installer TF + configurer Copernicus pour le mode real_model."
        )

    model_status = {
        "mode":                ms_mode,
        "tf_available":        tf_available,
        "real_images":         has_real_images,
        "weights_loaded":      weights_used,
        "weights_path":        _UNET_WEIGHTS_PATH,
        "weights_exist":       weights_exist,
        "sentinel_configured": sentinel_configured,
        "real_model_count":    real_count,
        "total_points":        total,
        "note":                ms_note,
    }

    # ── Étape 4 : Score agricole + assemblage ─────────────────────────────────
    _log("Étape 4/4 — Calcul scores agricoles + assemblage...", 72, 4)
    results = []
    computed_at = datetime.utcnow().isoformat() + "Z"

    for idx, pt in enumerate(SENEGAL_GRID):
        pct = 72 + int((idx / total) * 25)
        _log(f"Étape 4/4 — Score : {pt['name']} ({idx + 1}/{total})", pct, 4)
        w           = weather_grid.get(pt["id"], {})
        ndvi        = float(ndvi_grid.get(pt["id"]) or _ndvi_seasonal(pt["id"]))
        ndvi_source = ndvi_source_grid.get(pt["id"], "unknown")
        score       = compute_agri_score(w, ndvi)
        cloud       = cloud_results.get(pt["id"], {})
        dq          = _build_data_quality(w, ndvi_source, cloud, weather_error=(not w))

        results.append({
            **pt,
            "weather":          w,
            "ndvi":             ndvi,
            "ndvi_source":      ndvi_source,
            "cloud_analysis":   cloud,
            "agri_score":       score,
            "data_quality":     dq,
            "processing_mode":  cloud.get("processing_mode", "simulated"),
            "pipeline_version": PIPELINE_VERSION,
            "computed_at":      computed_at,
            "updated_at":       computed_at,
        })

    _upd(
        status="done", progress=100,
        step="Données prêtes ✓ — 21 points, 14 régions",
        data=results,
        done_at=datetime.utcnow().isoformat() + "Z",
        model_status=model_status,
        pipeline_version=PIPELINE_VERSION,
    )
    _log("Données prêtes ✓", 100)


def start_loading(force: bool = False):
    """Démarre le chargement en thread de fond (une seule instance à la fois)."""
    global _loading_thread
    with _lock:
        status = _state["status"]
        if not force and status in ("loading", "done"):
            return
        if _loading_thread and _loading_thread.is_alive():
            return
        if force:
            _cache.clear()
            logger.info("Cache vidé (force reload)")

    t = threading.Thread(target=_run_loading, daemon=True, name="satellite-loader")
    _loading_thread = t
    t.start()


def get_senegal_full_data() -> List[dict]:
    """Retourne les données si prêtes, lance le chargement sinon."""
    s = get_state()
    if s["status"] == "done" and s["data"]:
        return s["data"]
    start_loading()
    return []
