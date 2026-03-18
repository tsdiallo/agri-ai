# Pipeline: Des Données à l'App

## Architecture Complète

```
┌─────────────────────────────────────────────────────────────────┐
│                    COLLECTE DES DONNÉES                          │
├─────────────────┬─────────────────┬─────────────────────────────┤
│   OPEN-METEO    │   SENTINEL-2    │        FAO/ISRIC          │
│   (Météo)       │   (Satellites)  │        (Sols)              │
│   API gratuite   │   AWS/STAC      │        Téléchargement      │
└────────┬────────┴────────┬────────┴──────────────┬────────────┘
         │                  │                        │
         ▼                  ▼                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STOCKAGE (Database)                               │
│              PostgreSQL + PostGIS + MinIO                        │
│   - Données météo (time series)                                 │
│   - Images satellites (MinIO)                                   │
│   - Métadonnées (PostgreSQL)                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PRÉTRAITEMENT                                   │
│   1. Nettoyage données                                          │
│   2. Normalisation                                             │
│   3. Génération labels (cloud cover, culture, sol)             │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  ENTRAÎNEMENT U-NET                              │
│   - Dataset: images + labels                                   │
│   - Training: 80% train, 20% test                              │
│   - Fine-tuning: weights pré-entraînées                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  API (FastAPI + Ollama)                          │
│   - /predict (U-Net)                                           │
│   - /chat (Ollama)                                             │
│   - /weather (Open-Meteo)                                       │
│   - /recommend (combinaison)                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  FRONTEND (Flutter)                              │
│   - Farmer pose une question                                     │
│   - App reçoit prédiction + conseil                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Étape 1: Collecte Automatique

### Script de collect (déjà créé)

```python
# data/collect_weather.py - Déjà fait ✅
python data/collect_weather.py
```

### Collecte Images Satellites

```python
# data/download_sentinel.py (À créer)

from pystac_client import Client
import planetary_computing as pc

# Connexion STAC (AWS)
catalog = Client.open("https://earth-search.aws.element84.com/v1")

# Zone: Dakar
bbox = [-17.6, 14.6, -17.3, 14.8]

# Rechercher images Sentinel-2
items = catalog.search(
    collections=["sentinel-2-l2a"],
    bbox=bbox,
    datetime="2025-01-01/2025-12-31",
    query={"eo:cloud_cover": {"lt": 20}}  # Images peu nuageuses
).item_collection()

# Télécharger les images
for item in items:
    # Charger image
    asset = item.assets["visual"]
    # Sauvegarder dans MinIO/S3
    print(f"Downloaded: {item.id}")
```

---

## Étape 2: Génération des Labels

### Pour U-Net (Couverture Nuageuse)

```python
# labels/cloud_labels.py

def generate_cloud_labels(sentinel_item):
    """
    Génère un masque de couverture nuageuse
    à partir des métadonnées Sentinel-2
    """
    # Utiliser le band QA (Quality Assurance)
    # ou le Scene Classification Layer (SCL)
    
    scl = sentinel_itemassets["SCL"].href
    
    # Classes SCL:
    # 0: No Data
    # 1: Saturated / Defective
    # 3: Cloud Shadows
    # 8: Medium Probability Clouds
    # 9: High Probability Clouds
    # 10: Thin Cirrus
    
    cloud_classes = [3, 8, 9, 10]
    
    # Créer masque binaire
    mask = is_in(scl, cloud_classes)
    return mask  # 1 = nuage, 0 = clair
```

### Pour Classification Sols

```python
def get_soil_data(lat, lon):
    """Récupère les données sols FAO"""
    url = f"https://rest.isric.org/ubremus/point/{lat},{lon}"
    response = requests.get(url)
    return response.json()
```

---

## Étape 3: Entraînement U-Net

```python
# models/train_unet.py

import tensorflow as tf
from tensorflow.keras import layers

def unet_model(input_shape=(256, 256, 3)):
    """Modèle U-Net pour segmentation"""
    inputs = layers.Input(input_shape)
    
    # Encoder
    c1 = layers.Conv2D(64, 3, padding='same', activation='relu')(inputs)
    c1 = layers.Conv2D(64, 3, padding='same', activation='relu')(c1)
    p1 = layers.MaxPooling2D(2)(c1)
    
    # ... (plus de couches)
    
    # Decoder
    u6 = layers.Conv2DTranspose(64, 2, strides=2, padding='same')(c5)
    u6 = layers.concatenate([u6, c4])
    c6 = layers.Conv2D(64, 3, padding='same', activation='relu')(u6)
    
    outputs = layers.Conv2D(1, 1, activation='sigmoid')(c6)
    
    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    return model

# Entraîner
model = unet_model()
model.fit(
    train_images,  # Images satellites
    train_masks,   # Labels (nuages)
    epochs=50,
    batch_size=16,
    validation_split=0.2
)

# Sauvegarder le modèle
model.save('models/unet_cloud.keras')
```

---

## Étape 4: Prédiction dans l'App

```python
# backend/predict.py

from tensorflow.keras.models import load_model
import numpy as np

model = load_model('models/unet_cloud.keras')

def predict_cloud_cover(image_path):
    """Prédit le % de couverture nuageuse"""
    # Charger et prétraiter l'image
    img = load_img(image_path, target_size=(256, 256))
    img_array = img_to_array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    
    # Prédiction
    mask = model.predict(img_array)
    
    # Calculer % nuages
    cloud_percent = (mask > 0.5).sum() / mask.size * 100
    
    return {
        'cloud_cover': cloud_percent,
        'prediction': 'Favorable' if cloud_percent < 30 else 'Défavorable'
    }
```

---

## Étape 5: Intégration API

```python
# backend/api.py (Complété)

@app.get("/predict/{lat}/{lon}")
def predict_conditions(lat: float, lon: float):
    """Prédit les conditions pour une position"""
    
    # 1. Obtenir image satellite récente
    satellite_img = get_satellite_image(lat, lon)
    
    # 2. U-Net prédit couverture nuageuse
    cloud_prediction = predict_cloud_cover(satellite_img)
    
    # 3. Open-Meteo donne la météo
    weather = get_weather(lat, lon)
    
    # 4. FAO donne les sols
    soil = get_soil_data(lat, lon)
    
    # 5. Ollama génère une recommandation
    prompt = f"""
    Données:
    - Couverture nuageuse: {cloud_prediction['cloud_cover']}%
    - Température: {weather['temperature']}°C
    - Précipitations: {weather['precipitation']}mm
    - Humidité: {weather['humidity']}%
    - Type de sol: {soil['type']}
    
    Conseils pour les cultures locales?
    """
    
    recommendation = ollama.chat(prompt)
    
    return {
        'cloud_cover': cloud_prediction,
        'weather': weather,
        'soil': soil,
        'recommendation': recommendation
    }
```

---

## Résumé du Pipeline

| Étape | Script | Status |
|-------|--------|--------|
| Collecte météo | `collect_weather.py` | ✅ Créé |
| Collecte satellites | `download_sentinel.py` | À créer |
| Génération labels | `cloud_labels.py` | À créer |
| Entraînement U-Net | `train_unet.py` | À créer |
| Prédiction | `predict.py` | À créer |
| API | `api.py` | ✅ Créé |

---

## Prochaine Étape

Créer le script de téléchargement Sentinel-2 ?

