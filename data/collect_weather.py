#!/usr/bin/env python3
"""
AgriAI - Collecte données météo depuis Open-Meteo
Collecte automatique des données pour les villes africaines
"""

import requests
import json
import time
from datetime import datetime
import os

# Configuration
CITIES = {
    "Dakar": {"lat": 14.6925, "lon": -17.4467},
    "Bamako": {"lat": 12.6392, "lon": -8.0029},
    "Abidjan": {"lat": 5.3600, "lon": -4.0083},
    "Ouagadougou": {"lat": 12.3714, "lon": -1.5197},
    "Niamey": {"lat": 13.5127, "lon": 2.1126},
    "Thiès": {"lat": 14.7954, "lon": -16.9281},
    "Saint-Louis": {"lat": 16.0179, "lon": -16.4896},
}

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

def collect_weather(city: str, lat: float, lon: float) -> dict:
    """Collecte les données météo pour une ville"""
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,cloud_cover,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,sunrise,sunset",
        "timezone": "Africa/Dakar",
        "forecast_days": 7
    }
    
    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
        data = response.json()
        
        # Ajouter les métadonnées
        data["city"] = city
        data["collected_at"] = datetime.now().isoformat()
        
        return {"success": True, "data": data}
    except Exception as e:
        return {"success": False, "error": str(e), "city": city}

def save_to_file(data: dict, filename: str):
    """Sauvegarde les données dans un fichier JSON"""
    os.makedirs("data", exist_ok=True)
    filepath = f"data/{filename}.json"
    
    with open(filepath, "a") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")
    
    return filepath

def get_weather_code_meaning(code: int) -> str:
    """Convertit le code météo en texte"""
    meanings = {
        0: "Ciel dégagé",
        1: " Mainly clear",
        2: "Partiellement nuageux",
        3: "Couvert",
        45: "Brouillard",
        48: "Brouillard givrant",
        51: "Bruine légère",
        53: "Bruine modérée",
        55: "Bruine dense",
        61: "Pluie légère",
        63: "Pluie modérée",
        65: "Forte pluie",
        71: "Neige légère",
        73: "Neige modérée",
        75: "Forte neige",
        80: "Averses légères",
        81: "Averses modérées",
        82: "Fortes averses",
        95: "Orage",
        96: "Orage avec grêle",
    }
    return meanings.get(code, "Inconnu")

def print_summary(data: dict):
    """Affiche un résumé des données collectées"""
    if not data.get("success"):
        print(f"  ❌ Erreur: {data.get('error')}")
        return
    
    city = data["data"]["city"]
    current = data["data"].get("current", {})
    
    print(f"\n🌍 {city}:")
    print(f"   🌡️  Temp: {current.get('temperature_2m', 'N/A')}°C")
    print(f"   💧 Humidité: {current.get('relative_humidity_2m', 'N/A')}%")
    print(f"   🌧️  Précipitations: {current.get('precipitation', 'N/A')}mm")
    print(f"   ☁️  Nuages: {current.get('cloud_cover', 'N/A')}%")

def main():
    """Collecte les données pour toutes les villes"""
    print("🌾 AgriAI - Collecte données météo")
    print("=" * 50)
    
    results = []
    
    for city, coords in CITIES.items():
        print(f"\n📡 Collecte {city}...")
        result = collect_weather(city, coords["lat"], coords["lon"])
        
        if result["success"]:
            # Sauvegarder
            filename = f"weather_{datetime.now().strftime('%Y%m%d')}"
            filepath = save_to_file(result["data"], filename)
            print_summary(result)
            print(f"   ✅ Sauvegardé dans {filepath}")
        else:
            print(f"   ❌ Erreur: {result.get('error')}")
        
        results.append(result)
        time.sleep(1)  # Rate limiting
    
    # Résumé
    print("\n" + "=" * 50)
    print("📊 RÉSUMÉ:")
    successful = sum(1 for r in results if r["success"])
    print(f"   ✅ {successful}/{len(CITIES)} villes collectées")
    print(f"   ❌ {len(CITIES) - successful} erreurs")

if __name__ == "__main__":
    main()
