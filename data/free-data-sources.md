# 🛰️ Sources de Données Gratuites pour AgriAI

> Documentation des sources de données open source à utiliser pour améliorer les modèles U-Net.

---

## 📡 APIs et Données Gratuites

### 🌤️ Météo (Deja utilisé)

| Source | URL | Variables |
|--------|-----|-----------|
| **Open-Meteo** | api.open-meteo.com | Temp, precip, humidité, nubes |
| **NOAA** | data.noaa.gov | Données historiques |

---

### 🛰️ Images Satellites

| Source | Type | Résolution | Accès |
|--------|------|------------|--------|
| **Copernicus (Sentinel-2)** | Optique | 10m | Gratuit |
| **Copernicus (Sentinel-1)** | Radar | 10m | Gratuit |
| **Landsat 8/9** | Optique | 30m | Gratuit |
| **NASA EarthData** | Multi | Variable | Gratuit |
| **USGS EarthExplorer** | Images | Variable | Gratuit |

### Accès Sentinel (Recommandé)

```python
# Télécharger depuis AWS
import boto3

s3 = boto3.client('s3')
# Sentinel-2 sur AWS Public Data

# OU via STAC API
from pystac_client import Client

catalog = Client.open("https://earth-search.aws.element84.com/v1")
items = catalog.search(
    collections=["sentinel-2-l2a"],
    bbox=[-17.5, 14.5, -17.3, 14.7],  # Dakar
    datetime="2025-01-01/2025-12-31"
).item_collection()
```

### NASA EarthData

| Dataset | Description |
|---------|-------------|
| **MODIS** | Température surface, végétation |
| **VIIRS** | Lumière nocturne, feu |
| **GPM** | Précipitations globales |
| **AIRS** | Humidité atmosphérique |

```python
# NASA EarthData API
# Inscription: https://urs.earthdata.nasa.gov
NASA_API_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
```

---

## 🌍 Données pour l'Agriculture

### Sols

| Source | Description | URL |
|--------|-------------|-----|
| **FAO Soils** | Cartographie sols mondiaux | fao.org/soils |
| **ISRIC** | Base données sols | isric.org |
| **OpenLandMap** | Données sols | openlandmap.org |

### Cultures

| Source | Description |
|--------|-------------|
| **Crop Calendars** | Calendrier cultures FAO |
| **GEOGLAM** | Surface cultivée |
| **NDVI Data** | Végétation (MODIS) |

### Hydrographie

| Source | Description |
|--------|-------------|
| **HydroSHEDS** | Cours d'eau |
| **OpenStreetMap** | données géographiques |

---

## 🔧 Pipeline de Données Recommandé

```
┌─────────────────────────────────────────────────────────────┐
│                    SOURCES DE DONNÉES                          │
├─────────────────┬─────────────────┬──────────────────────────┤
│  Open-Meteo    │   Copernicus    │      FAO/ISRIC          │
│  (Météo)       │   (Satellites)  │      (Sols)              │
└────────┬────────┴────────┬────────┴────────────┬─────────────┘
         │                 │                      │
         ▼                 ▼                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    PRÉTRAITEMENT                             │
│  - Nettoyage                                                │
│  - Normalisation                                            │
│  - Augmentation (cloud, season)                            │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    U-NET MODEL                               │
│  Entraînement sur:                                           │
│  - Images Sentinel-2 (RGB + NIR)                           │
│  - Labels: cloud cover, vegetation, water                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 💰 Coût Total

| Composant | Coût |
|-----------|------|
| Open-Meteo | Gratuit |
| Copernicus/Sentinel | Gratuit |
| NASA EarthData | Gratuit |
| FAO/ISRIC | Gratuit |
| **Total** | **0€** |

---

## 📋 Checklist Implémentation

- [ ] Configurer accès AWS (Sentinel-2)
- [ ] Intégrer STAC API
- [ ] Télécharger dataset Sentinel-2 (Dakar)
- [ ] Labeliser les images (nuages, cultures)
- [ ] Entraîner U-Net
- [ ] Fine-tuning avec données locales

---

*Document pour AgriAI - 2026*
