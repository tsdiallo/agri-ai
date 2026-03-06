"""
AgriAI - Service de données pour tout le Sénégal
=================================================
Sources :
  - Météo / nuages : Open-Meteo (ECMWF IFS, assimile Meteosat/MSG)
  - NDVI           : NASA MODIS MOD13Q1 250m, ORNL REST API (sans clé)
  - Couverture nuageuse : estimateur proxy FFT (simulation visuelle)
                         ou vrai modèle U-Net TF si disponible

Modes de traitement nuageux :
  - "simulated"  : estimateur proxy FFT calibré sur mesure météo Open-Meteo.
                   PAS une vraie segmentation d'image satellite.
                   La donnée cloud_cover vient d'Open-Meteo (mesure météo agrégée).
                   Le masque spatial est une visualisation proxy, non une analyse réelle.
  - "unavailable": modèle réel non disponible (TensorFlow absent ou erreur).
                   Note : même si TF est présent, sans vraie image satellite en entrée
                   le résultat reste "simulated" — voir TODO dans _try_real_cloud_model.

Chargement asynchrone dans un thread de fond.
Le frontend poll /senegal/status.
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

logger = logging.getLogger("satellite")

PIPELINE_VERSION = "2.1.0"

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
CACHE_FILE     = os.path.join(
    os.getenv("DATA_DIR", "/tmp"), "senegal_satellite_cache.json"
)
CACHE_TTL_WX   = 1800   # 30 min
CACHE_TTL_NDVI = 86400  # 24 h

# ── État de chargement (thread-safe) ─────────────────────────────────────────
_lock  = threading.Lock()
_state: Dict[str, Any] = {
    "status":       "idle",   # idle | loading | done | error
    "progress":     0,        # 0-100
    "step":         "En attente",
    "step_index":   0,
    "total_steps":  0,
    "log":          [],       # liste de messages horodatés
    "data":         [],
    "error":        None,
    "started_at":   None,
    "done_at":      None,
    "model_status": {
        "mode":        "unavailable",   # simulated | unavailable
        "tf_available": False,
        "real_images":  False,          # True seulement si vraies images satellite fournies
        "note":        "Non initialisé",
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
    """Met à jour l'état de façon thread-safe."""
    with _lock:
        _state.update(kw)


def _log(msg: str, progress: int, step_index: int = None):
    """Enregistre une étape et met à jour la progression."""
    ts = datetime.utcnow().strftime("%H:%M:%S")
    with _lock:
        _state["step"]     = msg
        _state["progress"] = progress
        if step_index is not None:
            _state["step_index"] = step_index
        _state["log"].append({"ts": ts, "msg": msg, "pct": progress})
    logger.info("[%3d%%] %s", progress, msg)
    print(f"[satellite] {ts} [{progress:3d}%] {msg}", flush=True)


# ── Cache JSON ────────────────────────────────────────────────────────────────
def _load_cache() -> dict:
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE) as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_cache(cache: dict):
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w") as f:
            json.dump(cache, f, default=str)
    except Exception as e:
        logger.warning("Cache save error: %s", e)
        print(f"[satellite] cache save error: {e}", flush=True)


# ── Estimateur proxy de couverture nuageuse (FFT) ─────────────────────────────
def _cloud_proxy_fft_estimator(cloud_pct: float, point_id: str) -> dict:
    """
    Estimateur proxy de couverture nuageuse basé sur bruit gaussien + filtre FFT.

    IMPORTANT — Ce n'est PAS une segmentation satellite réelle :
    - La donnée d'entrée (cloud_pct) vient d'Open-Meteo (mesure météo agrégée).
    - Le masque généré est un proxy visuel spatial pseudo-réaliste calibré sur cloud_pct.
    - Aucune vraie image satellite n'est analysée.
    - processing_mode = "simulated"

    Principe :
    1. Générer un champ de bruit gaussien 32×32
    2. Lisser par filtre passe-bas FFT → structures spatiales cohérentes
    3. Calibrer le seuil pour que le % de pixels nuageux ≈ cloud_pct d'Open-Meteo
    4. Retourner catégorie + métadonnées de traçabilité
    """
    size  = 32
    seed  = hash(point_id) % (2**31)
    rng   = np.random.default_rng(seed=seed)
    noise = rng.standard_normal((size, size)).astype(np.float32)

    # Filtre passe-bas dans le domaine fréquentiel
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    sigma    = 3.5
    kernel   = np.exp(-2 * np.pi**2 * sigma**2 * (fy**2 + fx**2))
    smoothed = np.real(np.fft.ifft2(np.fft.fft2(noise) * kernel))

    # Normaliser [0, 1]
    mn, mx   = smoothed.min(), smoothed.max()
    smoothed = (smoothed - mn) / (mx - mn + 1e-8)

    # Calibrer le seuil pour correspondre à cloud_pct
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
        "cloud_cover":      round(actual, 1),
        "category":         cat,
        "favorable":        fav,
        "mask_size":        f"{size}×{size}",
        "source":           "Open-Meteo (mesure météo agrégée)",
        "processing_mode":  "simulated",
        "confidence":       0.70,  # confiance sur la catégorie (donnée réelle), proxy visuel
        "model_note": (
            "Estimation basée sur la mesure météo Open-Meteo. "
            "Le masque spatial est un proxy visuel (FFT), pas une segmentation satellite."
        ),
        "measured":         round(cloud_pct, 1),
    }


def _try_real_cloud_model(cloud_pct: float, point_id: str) -> Optional[dict]:
    """
    Tente d'utiliser le modèle U-Net TensorFlow (models/unet.py).

    IMPORTANT :
    - Si TF est disponible mais qu'aucune vraie image satellite n'est fournie,
      l'entrée reste synthétique → processing_mode = "simulated" (pas "real_model").
    - Pour passer en mode "real_model", il faut fournir de vraies images Sentinel-2
      ou similaires. Voir TODO ci-dessous.
    - Retourne None si TF est absent ou en cas d'erreur.

    TODO (priorité haute) : remplacer l'image synthétique par une vraie image
    satellite (Sentinel-2 via Copernicus Open Access Hub, ou Landsat via USGS EarthExplorer).
    """
    try:
        sys.path.insert(0, "/app/models")
        from unet import CloudPredictor  # type: ignore

        # TODO: Remplacer cette image synthétique par une vraie image satellite.
        # Tant que l'entrée est synthétique, le résultat reste "simulated"
        # même si le modèle TF tourne réellement.
        size  = 64
        seed  = hash(point_id) % (2**31)
        rng   = np.random.default_rng(seed=seed)
        img   = rng.uniform(0, 1, (size, size, 3)).astype(np.float32)
        target = np.clip(cloud_pct / 100.0, 0.0, 1.0)
        img    = img * target + (img - img.mean()) * 0.2
        img    = np.clip(img, 0, 1)

        predictor = CloudPredictor()
        result    = predictor.predict_from_array(img)
        result["source"]          = "Modèle U-Net TF (entrée synthétique)"
        result["processing_mode"] = "simulated"  # entrée synthétique → pas réel
        result["measured"]        = cloud_pct
        result["confidence"]      = 0.50  # faible : entrée aléatoire, pas une vraie image
        result["model_note"] = (
            "Modèle U-Net TF disponible mais entrée synthétique (pas de vraie image satellite). "
            "Résultat non représentatif d'une vraie segmentation."
        )
        logger.info(
            "Modèle U-Net TF utilisé pour %s (entrée synthétique — processing_mode=simulated)",
            point_id,
        )
        return result

    except ImportError:
        logger.warning(
            "TensorFlow non disponible — estimateur proxy FFT utilisé pour %s. "
            "Installer TensorFlow et fournir de vraies images pour activer le mode real_model.",
            point_id,
        )
        return None
    except Exception as e:
        logger.warning(
            "Erreur modèle U-Net TF pour %s (%s) — fallback estimateur proxy FFT.",
            point_id, e,
        )
        return None


def estimate_cloud_cover(cloud_pct: float, point_id: str) -> dict:
    """
    Estime la couverture nuageuse pour un point.

    Tente d'abord le modèle U-Net TF si disponible, sinon utilise l'estimateur
    proxy FFT. Dans les deux cas avec les ressources actuelles, processing_mode
    sera "simulated" (pas de vraie segmentation satellite).
    """
    result = _try_real_cloud_model(cloud_pct, point_id)
    if result is not None:
        return result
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
            "temperature": t_s,
            "humidity":    h_s,
            "rain":        r_s,
            "clouds":      c_s,
            "ndvi":        n_s,
        },
    }


def _build_data_quality(
    weather: dict,
    ndvi_source: str,
    cloud_result: dict,
    weather_error: bool = False,
) -> dict:
    """
    Construit les flags de qualité des données pour un point.

    Flags possibles :
    - missing_weather        : données météo absentes ou incomplètes
    - interpolated_ndvi      : NDVI climatologique (MODIS indisponible)
    - simulated_cloud        : analyse nuageuse simulée (pas de vraie segmentation)
    - low_cloud_confidence   : confiance faible sur l'estimation nuageuse
    """
    flags = []

    if weather_error or not any(v is not None for v in weather.values()):
        flags.append("missing_weather")

    if ndvi_source == "climatological":
        flags.append("interpolated_ndvi")

    if cloud_result.get("processing_mode") == "simulated":
        flags.append("simulated_cloud")

    if cloud_result.get("confidence", 1.0) < 0.6:
        flags.append("low_cloud_confidence")

    return {
        "flags":      flags,
        "has_issues": len(flags) > 0,
    }


# ── Météo Open-Meteo (un seul appel pour 21 points) ──────────────────────────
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


# ── NDVI MODIS (point par point avec fallback immédiat) ───────────────────────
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
    """NDVI MODIS pour un point. Timeout court pour ne pas bloquer."""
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
    """Thread de fond : météo → NDVI → estimation nuageuse → score → résultat."""
    total = len(SENEGAL_GRID)

    # Détecter si TF est disponible (une seule fois)
    tf_available = False
    try:
        import tensorflow  # noqa: F401
        tf_available = True
        logger.info("TensorFlow détecté — modèle U-Net TF disponible (entrée synthétique)")
    except ImportError:
        logger.info(
            "TensorFlow absent — estimateur proxy FFT sera utilisé pour la couverture nuageuse. "
            "processing_mode = 'simulated'"
        )

    model_status = {
        "mode":        "simulated",   # toujours simulated avec les ressources actuelles
        "tf_available": tf_available,
        "real_images":  False,        # TODO: passer à True quand de vraies images sont fournies
        "note": (
            "Modèle U-Net TF disponible (entrée synthétique)"
            if tf_available else
            "Estimateur proxy FFT — TensorFlow absent. "
            "Installer TF et fournir de vraies images satellite pour activer la vraie segmentation."
        ),
    }

    _upd(
        status="loading", progress=0, step_index=0, total_steps=4 + total,
        log=[], data=[], error=None, started_at=datetime.utcnow().isoformat() + "Z",
        model_status=model_status, pipeline_version=PIPELINE_VERSION,
    )

    cache = _load_cache()
    now   = time.time()

    # ── Étape 1 : Météo ───────────────────────────────────────────────────────
    _log("Étape 1/4 — Récupération météo Open-Meteo (21 points)...", 5, 1)
    weather_error = False
    try:
        if "weather" in cache and now - cache.get("weather_ts", 0) < CACHE_TTL_WX:
            weather_grid = cache["weather"]
            _log("Étape 1/4 — Météo depuis cache ✓", 10, 1)
        else:
            weather_grid = _fetch_weather_grid_raw()
            cache["weather"]    = weather_grid
            cache["weather_ts"] = now
            _save_cache(cache)
            _log("Étape 1/4 — Météo Open-Meteo reçue ✓ (21 points)", 10, 1)
    except Exception as e:
        logger.warning("Météo Open-Meteo inaccessible: %s — données par défaut utilisées", e)
        _log(f"Étape 1/4 — Météo : erreur ({e}), données par défaut", 10, 1)
        weather_grid  = {p["id"]: {} for p in SENEGAL_GRID}
        weather_error = True

    # ── Étape 2 : NDVI NASA MODIS (point par point) ───────────────────────────
    _log("Étape 2/4 — NDVI satellite NASA MODIS (MOD13Q1 250m)...", 12, 2)
    ndvi_grid:        Dict[str, float] = {}
    ndvi_source_grid: Dict[str, str]   = {}  # "modis" | "climatological"

    if "ndvi" in cache and now - cache.get("ndvi_ts", 0) < CACHE_TTL_NDVI:
        ndvi_grid = cache["ndvi"]
        # Cache ne stocke pas les sources → on marque comme inconnu mais non-interpolé
        ndvi_source_grid = {pt["id"]: "cache" for pt in SENEGAL_GRID}
        _log("Étape 2/4 — NDVI depuis cache ✓", 40, 2)
    else:
        modis_ok  = 0
        modis_fb  = 0
        for idx, pt in enumerate(SENEGAL_GRID):
            pct = 12 + int((idx / total) * 28)  # 12% → 40%
            _log(
                f"Étape 2/4 — NDVI MODIS : {pt['name']} ({idx + 1}/{total})",
                pct, 2,
            )
            ndvi = _fetch_ndvi_one(pt["lat"], pt["lon"], timeout=4.0)
            if ndvi is not None:
                ndvi_grid[pt["id"]]        = ndvi
                ndvi_source_grid[pt["id"]] = "modis"
                modis_ok += 1
            else:
                ndvi_grid[pt["id"]]        = _ndvi_seasonal(pt["id"])
                ndvi_source_grid[pt["id"]] = "climatological"
                modis_fb += 1
            time.sleep(0.15)   # anti-rate-limit léger

        src = f"MODIS OK:{modis_ok}, fallback climatologique:{modis_fb}"
        cache["ndvi"]    = ndvi_grid
        cache["ndvi_ts"] = now
        _save_cache(cache)
        _log(f"Étape 2/4 — NDVI terminé ✓ ({src})", 40, 2)

    # ── Étape 3 : Estimation de la couverture nuageuse ────────────────────────
    mode_label = "U-Net TF (synthétique)" if tf_available else "proxy FFT"
    _log(f"Étape 3/4 — Estimation nuageuse ({mode_label})...", 42, 3)
    cloud_results: Dict[str, dict] = {}
    for idx, pt in enumerate(SENEGAL_GRID):
        pct = 42 + int((idx / total) * 28)  # 42% → 70%
        _log(
            f"Étape 3/4 — Nuages : {pt['name']} ({idx + 1}/{total})",
            pct, 3,
        )
        w         = weather_grid.get(pt["id"], {})
        cloud_pct = float(w.get("cloud_cover") or 0)
        cloud_results[pt["id"]] = estimate_cloud_cover(cloud_pct, pt["id"])

    _log("Étape 3/4 — Estimation nuageuse terminée ✓", 70, 3)

    # ── Étape 4 : Score agricole + assemblage ─────────────────────────────────
    _log("Étape 4/4 — Calcul scores agricoles + assemblage...", 72, 4)
    results = []
    computed_at = datetime.utcnow().isoformat() + "Z"
    for idx, pt in enumerate(SENEGAL_GRID):
        pct = 72 + int((idx / total) * 25)  # 72% → 97%
        _log(
            f"Étape 4/4 — Score : {pt['name']} ({idx + 1}/{total})",
            pct, 4,
        )
        w           = weather_grid.get(pt["id"], {})
        ndvi        = float(ndvi_grid.get(pt["id"]) or _ndvi_seasonal(pt["id"]))
        ndvi_source = ndvi_source_grid.get(pt["id"], "unknown")
        score       = compute_agri_score(w, ndvi)
        cloud       = cloud_results.get(pt["id"], {})
        data_quality = _build_data_quality(
            w, ndvi_source, cloud, weather_error=(not w)
        )

        results.append({
            **pt,
            "weather":          w,
            "ndvi":             ndvi,
            "ndvi_source":      ndvi_source,
            "cloud_analysis":   cloud,
            "agri_score":       score,
            "data_quality":     data_quality,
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
            return   # déjà en cours

    t = threading.Thread(target=_run_loading, daemon=True, name="satellite-loader")
    _loading_thread = t
    t.start()


# ── API publique ──────────────────────────────────────────────────────────────
def get_senegal_full_data() -> List[dict]:
    """Retourne les données si prêtes, lance le chargement sinon."""
    s = get_state()
    if s["status"] == "done" and s["data"]:
        return s["data"]
    start_loading()
    return []
