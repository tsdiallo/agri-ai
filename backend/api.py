#!/usr/bin/env python3
"""
AgriAI - FastAPI Backend v2.1
"""

import logging
import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from ollama import Client

logging.basicConfig(level=logging.INFO, format="%(name)s | %(levelname)s | %(message)s")
logger = logging.getLogger("api")

app = FastAPI(
    title="AgriAI API",
    description="API pour l'assistant agricole — couverture tout le Sénégal",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Config ────────────────────────────────────────────────────────────────────
OLLAMA_HOST    = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
MODEL          = "llama3.2"

ollama_client = Client(host=OLLAMA_HOST)

SYSTEM_PROMPT = """Tu es AgriBot, un assistant agricole expert pour les farmers d'Afrique de l'Ouest.

Tu as accès aux données suivantes (avec indication de leur fiabilité) :
- Météo en temps réel (température, précipitations, humidité, nuages) — source : Open-Meteo
- Indice de végétation NDVI (état des cultures et du couvert végétal) — source : NASA MODIS
- Couverture nuageuse estimée — source : mesure météo Open-Meteo (estimation, pas d'image satellite réelle)
- Score d'aptitude agricole par région — calcul basé sur les indicateurs ci-dessus

IMPORTANT — Transparence sur les données :
- La couverture nuageuse est une ESTIMATION basée sur la météo, pas une analyse d'image satellite.
- Le NDVI peut être climatologique (valeur saisonnière) si les données MODIS sont indisponibles.
- Sois honnête sur l'incertitude quand les données sont interpolées ou estimées.
- Ne prétends pas avoir analysé des images satellite si ce n'est pas indiqué explicitement.

Ton rôle :
1. Répondre aux questions des farmers en français ou wolof
2. Donner des conseils pratiques adaptés au contexte local sénégalais
3. Recommander les cultures selon la saison, la météo et le NDVI
4. Alerter en cas de conditions dangereuses (canicule, sécheresse, pluies excessives)
5. Signaler clairement quand les données sont estimées ou incertaines

Style : Simple, pratique, encourageant. Utilise des exemples concrets du Sénégal.
"""

CITIES = {
    "dakar": (14.6925, -17.4467), "bamako": (12.6392, -8.0029),
    "abidjan": (5.3600, -4.0083), "ouagadougou": (12.3714, -1.5197),
    "niamey": (13.5127, 2.1126),  "thies": (14.7954, -16.9281),
    "saint-louis": (16.0179, -16.4896), "kaolack": (14.1652, -16.0726),
    "tambacounda": (13.7707, -13.6673), "ziguinchor": (12.5605, -16.2719),
    "kolda": (12.8951, -14.9506), "louga": (15.6194, -16.2249),
    "matam": (15.6559, -13.2553), "kedougou": (12.5557, -12.1748),
    "kaffrine": (14.1058, -15.5510),
}


class ChatRequest(BaseModel):
    message: str
    lang: Optional[str] = "fr"
    latitude:  Optional[float] = 14.6925
    longitude: Optional[float] = -17.4467


# ── Démarrage : lancer le chargement satellite immédiatement ─────────────────
@app.on_event("startup")
def on_startup():
    """Lance le chargement satellite dès le démarrage du serveur."""
    from satellite import start_loading
    start_loading()


# ── Endpoints de base ─────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "AgriAI API v2.1 — Sénégal complet", "version": "2.1.0"}


@app.get("/health")
def health():
    """Health check rapide (< 200 ms). Ne lance PAS d'inférence LLM."""
    ollama_ok, ollama_detail = False, "disconnected"
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=2)
        if r.status_code == 200:
            models        = [m.get("name", "") for m in r.json().get("models", [])]
            ollama_ok     = True
            ollama_detail = f"connected — modèles : {models or ['(aucun encore)']}"
    except Exception as e:
        ollama_detail = str(e)

    return {
        "status":        "healthy",
        "backend":       "ok",
        "ollama":        "connected" if ollama_ok else "starting",
        "ollama_detail": ollama_detail,
        "ollama_ready":  ollama_ok,
    }


# ── Météo par ville ───────────────────────────────────────────────────────────
@app.get("/weather/{city}")
def get_weather(city: str):
    city_key = city.lower().replace("é", "e").replace("è", "e")
    if city_key not in CITIES:
        raise HTTPException(404, detail=f"Ville '{city}' non trouvée")
    lat, lon = CITIES[city_key]
    params = {
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover,wind_speed_10m",
        "timezone": "Africa/Dakar",
    }
    try:
        cur = requests.get(OPEN_METEO_URL, params=params, timeout=10).json().get("current", {})
        return {
            "city":          city,
            "temperature":   cur.get("temperature_2m"),
            "humidity":      cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover":   cur.get("cloud_cover"),
            "weather_code":  cur.get("weather_code"),
            "wind_speed":    cur.get("wind_speed_10m"),
            "weather":       cur,
            "units": {
                "temperature":   "°C",
                "humidity":      "%",
                "precipitation": "mm",
                "cloud_cover":   "%",
                "wind_speed":    "km/h",
            },
            "source":        "Open-Meteo (ECMWF IFS)",
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


# ── Chat ──────────────────────────────────────────────────────────────────────
@app.post("/chat")
def chat(request: ChatRequest):
    try:
        params = {
            "latitude": request.latitude, "longitude": request.longitude,
            "current": "temperature_2m,relative_humidity_2m,precipitation,cloud_cover",
            "timezone": "Africa/Dakar",
        }
        cur = requests.get(OPEN_METEO_URL, params=params, timeout=10).json().get("current", {})

        # Construire un contexte structuré pour le LLM
        weather_lines = [
            "=== Données météo actuelles (Open-Meteo) ===",
            f"- Température    : {cur.get('temperature_2m', 'N/A')}°C",
            f"- Humidité       : {cur.get('relative_humidity_2m', 'N/A')}%",
            f"- Précipitations : {cur.get('precipitation', 'N/A')} mm",
            f"- Couverture nuageuse : {cur.get('cloud_cover', 'N/A')}% (mesure météo agrégée)",
        ]

        # Enrichir avec les données du pipeline satellite si disponibles
        ndvi_ctx = ""
        score_ctx = ""
        try:
            from satellite import get_senegal_full_data
            points = get_senegal_full_data()
            if points:
                # Trouver le point le plus proche par distance approximative
                best = min(
                    points,
                    key=lambda p: (p["lat"] - request.latitude) ** 2 + (p["lon"] - request.longitude) ** 2,
                )
                ndvi   = best.get("ndvi")
                source = best.get("ndvi_source", "unknown")
                score  = best.get("agri_score", {})
                cloud  = best.get("cloud_analysis", {})
                dq     = best.get("data_quality", {})

                ndvi_note = " (valeur climatologique saisonnière)" if source == "climatological" else " (NASA MODIS)"
                ndvi_ctx = (
                    f"\n=== Végétation / NDVI — {best['name']} ===\n"
                    f"- NDVI : {ndvi}{ndvi_note}\n"
                    f"- Nuages (mode) : {cloud.get('category', 'N/A')} "
                    f"[{cloud.get('processing_mode', 'simulated')} — {cloud.get('source', '')}]"
                )

                if score:
                    flags = dq.get("flags", []) if dq else []
                    score_ctx = (
                        f"\n=== Score agricole — {best['name']} ===\n"
                        f"- Score global   : {score.get('score', 'N/A')}/100 ({score.get('label', '')})\n"
                        f"- Conseil        : {score.get('advice', '')}\n"
                        f"- Détail         : température={score.get('breakdown', {}).get('temperature', '?')}, "
                        f"humidité={score.get('breakdown', {}).get('humidity', '?')}, "
                        f"NDVI={score.get('breakdown', {}).get('ndvi', '?')}\n"
                        + (f"- Avertissements : {', '.join(flags)}" if flags else "")
                    )
        except Exception as e:
            logger.debug("Enrichissement contexte chat impossible: %s", e)

        lang_instr = {
            "fr": "Réponds en français.",
            "wo": "Réponds en wolof (tu peux utiliser le français si nécessaire).",
            "en": "Answer in English.",
        }.get(request.lang, "Réponds en français.")

        full_context = "\n".join(weather_lines) + ndvi_ctx + score_ctx

        response = ollama_client.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": f"{SYSTEM_PROMPT}\n{lang_instr}"},
                {"role": "user",   "content": f"{full_context}\n\nQuestion : {request.message}"},
            ],
        )
        return {
            "response": response["message"]["content"],
            "weather": {
                "temperature": cur.get("temperature_2m"),
                "humidity":    cur.get("relative_humidity_2m"),
                "precipitation": cur.get("precipitation"),
                "cloud_cover": cur.get("cloud_cover"),
            },
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


# ── Recommandations ───────────────────────────────────────────────────────────
@app.get("/recommend/{city}")
def recommend(city: str):
    weather = get_weather(city)
    temp = weather.get("temperature") or 20
    hum  = weather.get("humidity") or 50
    rain = weather.get("precipitation") or 0
    recs: list = []
    advice: list = []

    if temp >= 25 and hum < 60:
        recs.append({
            "culture": "Mil",
            "reason":  f"Température {temp}°C et faible humidité ({hum}%) conviennent au mil",
            "advice":  "Semer dès maintenant, idéalement en début de saison des pluies",
        })
        recs.append({
            "culture": "Sorgho",
            "reason":  "Résistant à la chaleur et aux conditions semi-arides",
            "advice":  "Prévoir un apport en matière organique avant le semis",
        })
    if hum >= 70:
        recs.append({
            "culture": "Riz",
            "reason":  f"Humidité élevée ({hum}%) favorable à la riziculture",
            "advice":  "Vérifier la disponibilité en eau avant d'aménager les parcelles",
        })
    if rain > 10:
        recs.append({
            "culture": "Arachide",
            "reason":  f"Précipitations récentes ({rain} mm) favorables à la germination",
            "advice":  "Période favorable — semer dans les 48h si le sol est ressuié",
        })

    if temp > 35:
        advice.append("⚠️ Canicule — irriguer tôt le matin, éviter les travaux en plein soleil")
    if hum < 40:
        advice.append("⚠️ Sécheresse — irrigation recommandée, paillis conseillé")
    if rain > 30:
        advice.append("⚠️ Fortes pluies — risque de ruissellement, vérifier le drainage")

    return {
        "city":            city,
        "weather":         weather,
        "recommendations": recs,
        "advice":          advice,
    }


# ── Endpoints satellites ──────────────────────────────────────────────────────

@app.get("/senegal/status")
def senegal_status():
    """
    Retourne l'état du chargement satellite en temps réel.
    Pollé par le frontend.
    """
    from satellite import get_state, start_loading, PIPELINE_VERSION
    state = get_state()
    # Si idle, démarrer
    if state["status"] == "idle":
        start_loading()
        state = get_state()
    return {
        "status":           state["status"],       # idle | loading | done | error
        "progress":         state["progress"],     # 0-100
        "step":             state["step"],
        "step_index":       state["step_index"],
        "total_steps":      state.get("total_steps", 4),
        "log":              state["log"][-8:],     # dernières 8 lignes pour le frontend
        "point_count":      len(state["data"]),
        "started_at":       state["started_at"],
        "done_at":          state["done_at"],
        "error":            state["error"],
        "model_status":     state.get("model_status", {}),
        "pipeline_version": state.get("pipeline_version", PIPELINE_VERSION),
    }


@app.get("/senegal/map")
def senegal_map():
    """
    Données complètes (21 points). Retourne immédiatement depuis le cache
    si disponible, sinon lance le chargement en fond et retourne un statut.
    """
    from satellite import get_state, start_loading, PIPELINE_VERSION
    state = get_state()

    if state["status"] == "done" and state["data"]:
        model_status = state.get("model_status", {})
        return {
            "ready":            True,
            "points":           state["data"],
            "count":            len(state["data"]),
            "done_at":          state["done_at"],
            "pipeline_version": state.get("pipeline_version", PIPELINE_VERSION),
            "model_status":     model_status,
            "processing_mode":  model_status.get("mode", "simulated"),
            "sources": {
                "weather": "Open-Meteo ECMWF IFS (données météo assimilées)",
                "ndvi":    "NASA MODIS MOD13Q1 250m, composite 16 jours (ORNL) — fallback climatologique si indisponible",
                "clouds":  (
                    "Estimation proxy FFT basée sur mesure météo Open-Meteo (pas de vraie segmentation satellite). "
                    "processing_mode = simulated"
                ),
            },
            "warnings": [
                "La couverture nuageuse est une estimation météo, pas une analyse d'image satellite.",
                "Le NDVI peut être une valeur climatologique saisonnière si MODIS est indisponible.",
            ],
        }

    start_loading()
    return {
        "ready":    False,
        "status":   state["status"],
        "progress": state["progress"],
        "step":     state["step"],
    }


@app.post("/senegal/reload")
def senegal_reload():
    """Force un rechargement complet (vide le cache)."""
    from satellite import start_loading
    start_loading(force=True)
    return {"message": "Rechargement lancé"}


@app.get("/senegal/weather")
def senegal_weather():
    from satellite import get_state
    state = get_state()
    if state["status"] != "done":
        raise HTTPException(503, detail="Données en cours de chargement")
    return {"points": [{"id": p["id"], "name": p["name"], "weather": p.get("weather", {})} for p in state["data"]]}


@app.get("/analyze")
def analyze_point(lat: float, lon: float):
    """Analyse détaillée pour n'importe quel point."""
    try:
        from satellite import _fetch_ndvi_one, _ndvi_seasonal, estimate_cloud_cover, compute_agri_score
        params = {
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,weather_code,wind_speed_10m",
            "timezone": "Africa/Dakar",
        }
        cur = requests.get(OPEN_METEO_URL, params=params, timeout=10).json().get("current", {})
        weather = {
            "temperature":   cur.get("temperature_2m"),
            "humidity":      cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover":   cur.get("cloud_cover"),
            "weather_code":  cur.get("weather_code"),
            "wind_speed":    cur.get("wind_speed_10m"),
        }
        ndvi_raw    = _fetch_ndvi_one(lat, lon, timeout=4.0)
        ndvi        = ndvi_raw if ndvi_raw is not None else _ndvi_seasonal(f"{lat},{lon}")
        ndvi_source = "modis" if ndvi_raw is not None else "climatological"
        cloud_pct   = float(cur.get("cloud_cover") or 0)
        point_id    = f"{lat},{lon}"
        cloud       = estimate_cloud_cover(cloud_pct, point_id)
        score       = compute_agri_score(weather, ndvi)

        warnings = []
        if ndvi_source == "climatological":
            warnings.append("NDVI non disponible via MODIS — valeur climatologique utilisée")
        if cloud.get("processing_mode") == "simulated":
            warnings.append(
                "Analyse nuageuse : estimation proxy (pas de vraie segmentation satellite). "
                "Source : mesure météo Open-Meteo."
            )

        return {
            "lat":              lat,
            "lon":              lon,
            "weather":          weather,
            "ndvi":             ndvi,
            "ndvi_source":      ndvi_source,
            "cloud_analysis":   cloud,
            "agri_score":       score,
            "processing_mode":  cloud.get("processing_mode", "simulated"),
            "confidence":       cloud.get("confidence", 0.7),
            "warnings":         warnings,
            "units": {
                "temperature": "°C", "humidity": "%",
                "precipitation": "mm", "cloud_cover": "%", "wind_speed": "km/h",
            },
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


# ── Statut des modèles ────────────────────────────────────────────────────────

@app.get("/models/status")
def models_status():
    """
    Retourne l'état de tous les modèles ML utilisés.
    Utile pour le monitoring et la transparence produit.
    """
    from satellite import get_model_status, PIPELINE_VERSION

    cloud_model = get_model_status()
    tf_available = cloud_model.get("tf_available", False)

    return {
        "pipeline_version": PIPELINE_VERSION,
        "models": {
            "cloud_estimator": {
                "name":        "Cloud Cover Estimator",
                "mode":        cloud_model.get("mode", "unavailable"),
                "tf_available": tf_available,
                "real_images":  cloud_model.get("real_images", False),
                "note":         cloud_model.get("note", ""),
                "description": (
                    "Estimateur proxy FFT (pas de vraie segmentation satellite). "
                    "Basé sur la mesure météo Open-Meteo."
                    if not tf_available else
                    "Modèle U-Net TF disponible mais entrée synthétique. "
                    "Nécessite de vraies images satellite pour le mode real_model."
                ),
                "upgrade_path": (
                    "Pour activer le mode real_model : "
                    "(1) installer TensorFlow, "
                    "(2) fournir de vraies images Sentinel-2 / Landsat, "
                    "(3) entraîner ou charger des poids pré-entraînés (models/unet.py)."
                ),
            },
        },
        "data_sources": {
            "weather":    {"name": "Open-Meteo", "status": "active", "type": "observation"},
            "ndvi":       {"name": "NASA MODIS MOD13Q1", "status": "active", "type": "satellite", "fallback": "climatological"},
            "satellite_images": {
                "name":   "Sentinel-2 / Landsat",
                "status": "not_configured",
                "note":   "Aucune image satellite réelle configurée. Nécessaire pour la vraie segmentation nuageuse.",
            },
        },
    }


@app.get("/sources/status")
def sources_status():
    """Retourne l'état de disponibilité des sources de données externes."""
    sources = {}

    # Open-Meteo
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": 14.69, "longitude": -17.44, "current": "temperature_2m"},
            timeout=5,
        )
        sources["open_meteo"] = {"status": "ok" if r.status_code == 200 else "error", "http_code": r.status_code}
    except Exception as e:
        sources["open_meteo"] = {"status": "error", "detail": str(e)}

    # NASA MODIS ORNL
    try:
        r = requests.get(
            "https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset",
            params={"latitude": 14.69, "longitude": -17.44, "startDate": "A2026001", "endDate": "A2026001"},
            timeout=6,
        )
        sources["nasa_modis"] = {"status": "ok" if r.status_code == 200 else "degraded", "http_code": r.status_code}
    except Exception as e:
        sources["nasa_modis"] = {"status": "error", "detail": str(e)}

    overall = "ok" if all(s["status"] == "ok" for s in sources.values()) else "degraded"
    return {"overall": overall, "sources": sources}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
