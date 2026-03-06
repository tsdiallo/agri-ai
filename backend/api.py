#!/usr/bin/env python3
"""
AgriAI - FastAPI Backend v2
"""

import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from ollama import Client

app = FastAPI(
    title="AgriAI API",
    description="API pour l'assistant agricole — couverture tout le Sénégal",
    version="2.0.0",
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

Tu as accès aux données :
- Météo en temps réel (température, précipitations, humidité, nuages)
- Indice de végétation NDVI (état des cultures et du couvert végétal)
- Analyse de couverture nuageuse par satellite (U-Net)
- Score d'aptitude agricole par région

Ton rôle :
1. Répondre aux questions des farmers en français ou wolof
2. Donner des conseils pratiques adaptés au contexte local sénégalais
3. Recommander les cultures selon la saison, la météo et le NDVI
4. Alerter en cas de conditions dangereuses (canicule, sécheresse, pluies excessives)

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
    return {"message": "AgriAI API v2 — Sénégal complet", "version": "2.0.0"}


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
            "city": city,
            "temperature": cur.get("temperature_2m"),
            "humidity": cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover": cur.get("cloud_cover"),
            "weather_code": cur.get("weather_code"),
            "wind_speed": cur.get("wind_speed_10m"),
            "weather": cur,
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
        weather_ctx = (
            f"Données météo actuelles :\n"
            f"- Température : {cur.get('temperature_2m', 'N/A')}°C\n"
            f"- Humidité    : {cur.get('relative_humidity_2m', 'N/A')}%\n"
            f"- Précipitations : {cur.get('precipitation', 'N/A')} mm\n"
            f"- Couverture nuageuse : {cur.get('cloud_cover', 'N/A')}%\n"
        )
        lang_instr = {
            "fr": "Réponds en français.",
            "wo": "Réponds en wolof (tu peux utiliser le français si nécessaire).",
            "en": "Answer in English.",
        }.get(request.lang, "Réponds en français.")

        response = ollama_client.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": f"{SYSTEM_PROMPT}\n{lang_instr}"},
                {"role": "user",   "content": f"{weather_ctx}\n\nQuestion : {request.message}"},
            ],
        )
        return {
            "response": response["message"]["content"],
            "weather": {
                "temperature": cur.get("temperature_2m"),
                "humidity": cur.get("relative_humidity_2m"),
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
    temp, hum, rain = weather.get("temperature") or 20, weather.get("humidity") or 50, weather.get("precipitation") or 0
    recs, alerts = [], []
    if temp >= 25 and hum < 60:
        recs += [{"culture": "Mil", "advice": "Semer dès maintenant"}, {"culture": "Sorgho", "advice": "Résistant à la chaleur"}]
    if hum >= 70: recs.append({"culture": "Riz", "advice": "Bon pour la riziculture"})
    if rain > 10: recs.append({"culture": "Arachide", "advice": "Période favorable"})
    if temp > 35: alerts.append("Canicule — irriguer tôt le matin")
    if hum < 40:  alerts.append("Sécheresse — irrigation recommandée")
    return {"city": city, "weather": weather, "recommendations": recs, "alerts": alerts}


# ── Endpoints satellites ──────────────────────────────────────────────────────

@app.get("/senegal/status")
def senegal_status():
    """
    Retourne l'état du chargement satellite en temps réel.
    Pollé par le frontend toutes les 500 ms.
    """
    from satellite import get_state, start_loading
    state = get_state()
    # Si idle, démarrer
    if state["status"] == "idle":
        start_loading()
        state = get_state()
    return {
        "status":      state["status"],      # idle | loading | done | error
        "progress":    state["progress"],    # 0-100
        "step":        state["step"],
        "step_index":  state["step_index"],
        "total_steps": state.get("total_steps", 4),
        "log":         state["log"][-8:],    # dernières 8 lignes pour le frontend
        "point_count": len(state["data"]),
        "started_at":  state["started_at"],
        "done_at":     state["done_at"],
        "error":       state["error"],
    }


@app.get("/senegal/map")
def senegal_map():
    """
    Données complètes (21 points). Retourne immédiatement depuis le cache
    si disponible, sinon lance le chargement en fond et retourne un statut.
    """
    from satellite import get_state, start_loading
    state = get_state()

    if state["status"] == "done" and state["data"]:
        return {
            "ready":   True,
            "points":  state["data"],
            "count":   len(state["data"]),
            "done_at": state["done_at"],
            "sources": {
                "weather": "Open-Meteo ECMWF IFS (données satellites assimilées)",
                "ndvi":    "NASA MODIS MOD13Q1 250m, composite 16 jours (ORNL)",
                "clouds":  "U-Net numpy/FFT (TensorFlow optionnel)",
            },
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
    """Analyse détaillée pour n'importe quel point du Sénégal."""
    try:
        from satellite import _fetch_ndvi_one, _ndvi_seasonal, analyze_cloud_cover, compute_agri_score
        params = {
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,weather_code,wind_speed_10m",
            "timezone": "Africa/Dakar",
        }
        cur = requests.get(OPEN_METEO_URL, params=params, timeout=10).json().get("current", {})
        weather = {
            "temperature": cur.get("temperature_2m"),
            "humidity": cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover": cur.get("cloud_cover"),
            "weather_code": cur.get("weather_code"),
            "wind_speed": cur.get("wind_speed_10m"),
        }
        ndvi      = _fetch_ndvi_one(lat, lon, timeout=4.0) or 0.20
        cloud_pct = float(cur.get("cloud_cover") or 0)
        return {
            "lat": lat, "lon": lon,
            "weather":        weather,
            "ndvi":           ndvi,
            "cloud_analysis": analyze_cloud_cover(cloud_pct, f"{lat},{lon}"),
            "agri_score":     compute_agri_score(weather, ndvi),
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
