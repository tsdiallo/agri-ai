# 📊 Collecte Données Open-Meteo

## Description

Script pour collecter et stocker les données climatiques depuis Open-Meteo API.

## Pourquoi Open-Meteo ?

| Avantage | Détail |
|----------|---------|
| ✅ Gratuit | Pas de clé API |
| ✅ Open source | AGPLv3 |
| ✅ Données historiques | Pour entrainer les modèles |
| ✅ Couverture mondiale | Idéal pour l'Afrique |
| ✅ Variables complètes | Température, précipitations, vent, humidité |

## Installation

```bash
pip install requests pandas sqlalchemy python-dotenv
```

## Collecte Quotidienne

```python
import requests
import pandas as pd
from datetime import datetime

# Villes africaines à collecter
CITIES = {
    'Dakar': (14.6925, -17.4467),
    'Bamako': (12.6392, -8.0029),
    'Abidjan': (5.3600, -4.0083),
    'Ouagadougou': (12.3714, -1.5197),
    'Niamey': (13.5127, 2.1126)
}

def collect_weather(city: str, lat: float, lon: float) -> dict:
    """Collecte données météo pour une ville"""
    url = f"https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': lat,
        'longitude': lon,
        'hourly': 'temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m',
        'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum,sunrise,sunset',
        'timezone': 'Africa/Dakar',
        'forecast_days': 7
    }
    response = requests.get(url, params=params)
    return response.json()

def save_to_database(data: dict, city: str):
    """Sauvegarde dans PostgreSQL"""
    # Sauvegarde dans la DB
    pass

# Collecte quotidienne
for city, (lat, lon) in CITIES.items():
    print(f"Collecting {city}...")
    data = collect_weather(city, lat, lon)
    save_to_database(data, city)
```

## Variables Collectées

| Variable | Description | Unité |
|----------|-------------|-------|
| temperature_2m | Température | °C |
| relative_humidity_2m | Humidité | % |
| precipitation | Précipitations | mm |
| rain | Pluie | mm |
| cloud_cover | Couverture nuageuse | % |
| wind_speed_10m | Vitesse du vent | km/h |
| weather_code | Code météo | WMO |

## Données pour U-Net

Pour l'analyse de couverture nuageuse avec U-Net :
- `cloud_cover` - pour entrainer le modèle
- Images satellites Copernicus (Sentinel-2)

## Scheduler

```bash
# Cron pour collecter chaque jour à 6h
0 6 * * * python /path/to/collect_weather.py
```

## Stockage

| Type | Outil |
|------|-------|
| Données brutes | PostgreSQL |
| Time series | TimescaleDB |
| Images | MinIO (S3) |

---

*Module développé pour AgriAI - 2026*
