#!/usr/bin/env python3
"""
AgriAI - FastAPI Backend
API pour le chatbot agricole
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from ollama import Client
import requests
from typing import Optional
import os

app = FastAPI(title="AgriAI API", description="API pour le chatbot agricole")

# Configuration
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Client Ollama
ollama_client = Client(host=OLLAMA_HOST)
MODEL = "llama3.2"

# Prompt système
SYSTEM_PROMPT = """Tu es AgriBot, un assistant agricole expert pour les farmers d'Afrique de l'Ouest.

Tu as accès aux données :
- Météo (température, précipitations, humidité, couverture nuageuse)
- Conseils sur les cultures
- Bonnes pratiques agricoles

Ton rôle :
1. Répondre aux questions des farmers en français ou wolof
2. Donner des conseils pratiques et adaptés au contexte local
3. Recommander des cultures selon la saison et la météo
4. Alerter en cas de conditions météorologiques dangereuses

Style : Simple, pratique, encourageant. Utilise des exemples concrets.
"""

class ChatRequest(BaseModel):
    message: str
    latitude: Optional[float] = 14.6925  # Dakar par défaut
    longitude: Optional[float] = -17.4467

class WeatherResponse(BaseModel):
    temperature: float
    humidity: float
    precipitation: float
    cloud_cover: float
    weather_code: int

@app.get("/")
def root():
    return {"message": "AgriAI API - Welcome!", "version": "1.0.0"}

@app.get("/health")
def health():
    """Vérifie que le serveur fonctionne"""
    try:
        # Tester Ollama
        ollama_client.chat(model=MODEL, messages=[{"role": "user", "content": "ping"}])
        return {"status": "healthy", "ollama": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "ollama": "disconnected", "error": str(e)}

@app.get("/weather/{city}")
def get_weather(city: str):
    """Récupère la météo pour une ville"""
    # Coordonnées des villes
    cities = {
        "dakar": (14.6925, -17.4467),
        "bamako": (12.6392, -8.0029),
        "abidjan": (5.3600, -4.0083),
        "ouagadougou": (12.3714, -1.5197),
        "niamey": (13.5127, 2.1126),
        "thies": (14.7954, -16.9281),
        "saint-louis": (16.0179, -16.4896),
    }
    
    city_lower = city.lower()
    if city_lower not in cities:
        raise HTTPException(status_code=404, detail=f"Ville '{city}' non trouvée")
    
    lat, lon = cities[city_lower]
    
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover",
        "timezone": "Africa/Dakar"
    }
    
    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        data = response.json()
        
        current = data.get("current", {})
        
        return {
            "city": city,
            "temperature": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "precipitation": current.get("precipitation"),
            "cloud_cover": current.get("cloud_cover"),
            "weather_code": current.get("weather_code"),
            "units": {
                "temperature": "°C",
                "humidity": "%",
                "precipitation": "mm",
                "cloud_cover": "%"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
def chat(request: ChatRequest):
    """Envoie un message au chatbot"""
    try:
        # Récupérer la météo
        weather_params = {
            "latitude": request.latitude,
            "longitude": request.longitude,
            "current": "temperature_2m,relative_humidity_2m,precipitation,cloud_cover",
            "timezone": "Africa/Dakar"
        }
        
        weather_response = requests.get(OPEN_METEO_URL, params=weather_params, timeout=10)
        weather_data = weather_response.json()
        
        # Formater la météo
        current = weather_data.get("current", {})
        weather_context = f"""
Données météo actuelles :
- Température : {current.get('temperature_2m', 'N/A')}°C
- Humidité : {current.get('relative_humidity_2m', 'N/A')}%
- Précipitations : {current.get('precipitation', 'N/A')}mm
- Couverture nuageuse : {current.get('cloud_cover', 'N/A')}%
"""
        
        # Envoyer à Ollama
        response = ollama_client.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"{weather_context}\n\nQuestion: {request.message}"}
            ]
        )
        
        return {
            "response": response['message']['content'],
            "weather": {
                "temperature": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "precipitation": current.get("precipitation"),
                "cloud_cover": current.get("cloud_cover")
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/recommend/{city}")
def recommend(city: str):
    """Donne des recommandations de cultures basées sur la météo"""
    # Récupérer la météo
    weather_url = f"/weather/{city}"
    try:
        weather = get_weather(city)
    except:
        raise HTTPException(status_code=404, detail="Ville non trouvée")
    
    temp = weather.get("temperature", 20)
    humidity = weather.get("humidity", 50)
    precip = weather.get("precipitation", 0)
    
    # Logique simple de recommandation
    recommendations = []
    
    if temp >= 25 and humidity < 60:
        recommendations.append({
            "culture": "Mil",
            "reason": "Conditions idéales pour le mil",
            "advice": "Semer maintenant, bonne période"
        })
        recommendations.append({
            "culture": "Sorgho",
            "reason": "Climat sec propice",
            "advice": "Résistant à la chaleur"
        })
    
    if humidity >= 70:
        recommendations.append({
            "culture": "Riz",
            "reason": "Humidité élevée",
            "advice": "Bon pour la riziculture"
        })
    
    if precip > 10:
        recommendations.append({
            "culture": "Arachide",
            "reason": "Suffisamment d'eau",
            "advice": "Période favorable"
        })
    
    # Conseils généraux
    general_advice = []
    if temp > 35:
        general_advice.append("Attention à la chaleur extreme - irriguer le matin")
    if humidity < 40:
        general_advice.append("Sécheresse - penser à l'irrigation")
    if precip == 0:
        general_advice.append("Pas de pluie - attendre avant de semer")
    
    return {
        "city": city,
        "weather": weather,
        "recommendations": recommendations,
        "advice": general_advice
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
