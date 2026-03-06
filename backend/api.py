#!/usr/bin/env python3
"""
AgriAI - FastAPI Backend v2
"""

import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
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
- Analyse de couverture nuageuse par satellite
- Score d'aptitude agricole par région

Ton rôle :
1. Répondre aux questions des farmers en français ou wolof
2. Donner des conseils pratiques adaptés au contexte local sénégalais
3. Recommander les cultures selon la saison, la météo et le NDVI
4. Alerter en cas de conditions dangereuses (canicule, sécheresse, pluies excessives)

Style : Simple, pratique, encourageant. Utilise des exemples concrets du Sénégal.
"""

# Coordonnées des villes (utilisé pour /weather/{city})
CITIES = {
    "dakar":        (14.6925, -17.4467),
    "bamako":       (12.6392, -8.0029),
    "abidjan":      (5.3600,  -4.0083),
    "ouagadougou":  (12.3714, -1.5197),
    "niamey":       (13.5127,  2.1126),
    "thies":        (14.7954, -16.9281),
    "saint-louis":  (16.0179, -16.4896),
    "kaolack":      (14.1652, -16.0726),
    "tambacounda":  (13.7707, -13.6673),
    "ziguinchor":   (12.5605, -16.2719),
    "kolda":        (12.8951, -14.9506),
    "louga":        (15.6194, -16.2249),
    "matam":        (15.6559, -13.2553),
    "kedougou":     (12.5557, -12.1748),
    "kaffrine":     (14.1058, -15.5510),
}


# ── Modèles Pydantic ──────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    lang: Optional[str] = "fr"
    latitude:  Optional[float] = 14.6925
    longitude: Optional[float] = -17.4467


# ── Endpoints de base ─────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "AgriAI API v2 — Sénégal complet", "version": "2.0.0"}


@app.get("/health")
def health():
    """
    Vérifie l'état des services.
    N'effectue PAS d'inférence LLM (trop lent pour un health check).
    """
    # Vérifier Ollama via son endpoint HTTP natif (rapide, < 100 ms)
    ollama_ok = False
    ollama_detail = "disconnected"
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=2)
        if r.status_code == 200:
            models = [m.get("name", "") for m in r.json().get("models", [])]
            ollama_ok     = True
            ollama_detail = f"connected — modèles : {models or ['(aucun encore)']}"
    except Exception as e:
        ollama_detail = str(e)

    return {
        "status":         "healthy",
        "backend":        "ok",
        "ollama":         "connected" if ollama_ok else "starting",
        "ollama_detail":  ollama_detail,
        "ollama_ready":   ollama_ok,
    }


# ── Météo par ville ───────────────────────────────────────────────────────────

@app.get("/weather/{city}")
def get_weather(city: str):
    city_lower = city.lower().replace("é", "e").replace("è", "e")
    if city_lower not in CITIES:
        raise HTTPException(404, detail=f"Ville '{city}' non trouvée")

    lat, lon = CITIES[city_lower]
    params = {
        "latitude":  lat,
        "longitude": lon,
        "current":   "temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover,wind_speed_10m",
        "timezone":  "Africa/Dakar",
    }

    try:
        resp = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        cur  = resp.json().get("current", {})
        return {
            "city":          city,
            "temperature":   cur.get("temperature_2m"),
            "humidity":      cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover":   cur.get("cloud_cover"),
            "weather_code":  cur.get("weather_code"),
            "wind_speed":    cur.get("wind_speed_10m"),
            "weather":       cur,  # alias pour compatibilité frontend
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


# ── Chat ──────────────────────────────────────────────────────────────────────

@app.post("/chat")
def chat(request: ChatRequest):
    try:
        # Météo du lieu
        params = {
            "latitude":  request.latitude,
            "longitude": request.longitude,
            "current":   "temperature_2m,relative_humidity_2m,precipitation,cloud_cover",
            "timezone":  "Africa/Dakar",
        }
        wx_resp = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        cur     = wx_resp.json().get("current", {})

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
            "weather":  {
                "temperature":   cur.get("temperature_2m"),
                "humidity":      cur.get("relative_humidity_2m"),
                "precipitation": cur.get("precipitation"),
                "cloud_cover":   cur.get("cloud_cover"),
            },
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


# ── Recommandations par ville ─────────────────────────────────────────────────

@app.get("/recommend/{city}")
def recommend(city: str):
    weather = get_weather(city)
    temp    = weather.get("temperature") or 20
    hum     = weather.get("humidity")    or 50
    rain    = weather.get("precipitation") or 0

    recommendations = []
    if temp >= 25 and hum < 60:
        recommendations += [
            {"culture": "Mil",    "reason": "Climat chaud et sec, idéal",       "advice": "Semer dès maintenant"},
            {"culture": "Sorgho", "reason": "Résistant à la chaleur",           "advice": "Bien adapté aux conditions"},
        ]
    if hum >= 70:
        recommendations.append({"culture": "Riz", "reason": "Humidité élevée", "advice": "Bon pour la riziculture"})
    if rain > 10:
        recommendations.append({"culture": "Arachide", "reason": "Eau suffisante", "advice": "Période favorable"})

    alerts = []
    if temp > 35:
        alerts.append("Canicule — irriguer tôt le matin")
    if hum < 40:
        alerts.append("Sécheresse — irrigation recommandée")
    if rain == 0:
        alerts.append("Pas de pluie — éviter de semer cette semaine")

    return {"city": city, "weather": weather, "recommendations": recommendations, "alerts": alerts}


# ── Endpoints satellites / Sénégal complet ───────────────────────────────────

@app.get("/senegal/map")
def senegal_map():
    """
    Données complètes pour les 21 points de la grille Sénégal.
    Retourne : météo + NDVI + analyse nuages + score agricole par point.
    Sources : Open-Meteo (météo/nuages, ECMWF), NASA MODIS ORNL (NDVI)
    """
    try:
        from satellite import get_senegal_full_data
        data = get_senegal_full_data()
        return {
            "points":   data,
            "count":    len(data),
            "sources": {
                "weather": "Open-Meteo (ECMWF IFS, données satellites assimilées)",
                "ndvi":    "NASA MODIS MOD13Q1 250m, composite 16 jours (ORNL)",
                "clouds":  "Open-Meteo cloud_cover + U-Net (si TensorFlow disponible)",
            },
        }
    except Exception as e:
        raise HTTPException(500, detail=f"Erreur satellite : {e}")


@app.get("/senegal/ndvi")
def senegal_ndvi():
    """NDVI pour les 21 points (NASA MODIS, fallback saisonnier)."""
    try:
        from satellite import fetch_ndvi_grid, SENEGAL_GRID
        ndvi_data = fetch_ndvi_grid()
        return {
            "ndvi":   ndvi_data,
            "points": [
                {**p, "ndvi": ndvi_data.get(p["id"])}
                for p in SENEGAL_GRID
            ],
            "source": "NASA MODIS MOD13Q1 (ou estimations climatologiques)",
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


@app.get("/senegal/weather")
def senegal_weather():
    """Météo pour les 21 points en une seule requête Open-Meteo."""
    try:
        from satellite import fetch_weather_grid, SENEGAL_GRID
        wx = fetch_weather_grid()
        return {
            "weather": wx,
            "points":  [{**p, "weather": wx.get(p["id"], {})} for p in SENEGAL_GRID],
            "source":  "Open-Meteo (ECMWF IFS)",
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


@app.get("/analyze")
def analyze_point(lat: float, lon: float):
    """
    Analyse détaillée pour n'importe quel point du Sénégal.
    Retourne : météo + NDVI (MODIS) + analyse nuages + score agricole.
    """
    try:
        from satellite import (
            fetch_ndvi_point, _ndvi_seasonal_fallback,
            analyze_cloud_cover, compute_agri_score,
        )

        # Météo
        params = {
            "latitude":  lat, "longitude": lon,
            "current":   "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,weather_code,wind_speed_10m",
            "timezone":  "Africa/Dakar",
        }
        resp    = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        cur     = resp.json().get("current", {})
        weather = {
            "temperature":   cur.get("temperature_2m"),
            "humidity":      cur.get("relative_humidity_2m"),
            "precipitation": cur.get("precipitation"),
            "cloud_cover":   cur.get("cloud_cover"),
            "weather_code":  cur.get("weather_code"),
            "wind_speed":    cur.get("wind_speed_10m"),
        }

        # NDVI
        ndvi = fetch_ndvi_point(lat, lon)
        if ndvi is None:
            ndvi = 0.20  # fallback générique

        cloud_pct = float(cur.get("cloud_cover") or 0)

        return {
            "lat":            lat,
            "lon":            lon,
            "weather":        weather,
            "ndvi":           ndvi,
            "cloud_analysis": analyze_cloud_cover(cloud_pct),
            "agri_score":     compute_agri_score(weather, ndvi),
        }
    except Exception as e:
        raise HTTPException(500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
