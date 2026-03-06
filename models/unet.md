# 🛰️ U-Net - Analyse Couverture Nuageuse

## Description

U-Net pour analyser les images satellites et prédire la couverture nuageuse. Cela aide à :
- Prévoir les jours ensoleillés
- Identifier les périodes idéales pour les récoltes
- Détecter les phénomène climatiques

## Pourquoi U-Net ?

| Avantage | Description |
|----------|-------------|
| 🏆 State-of-art | Excellent pour segmentation d'images |
| ⚡ Rapide | Temps réel possible |
| 📊 Précis | Bonne accuracy sur les images satellites |

## Architecture U-Net

```
Input Image (256x256x3)
    │
    ▼
Encoder (Conv + Pooling) ────▶ Bottleneck
    │                           │
    ▼                           ▼
Decoder (Conv + Up) ◀──▶ Skip Connections
    │
    ▼
Output (256x256x1) - Masque de segmentation
```

## Dataset

### Sources d'images

| Source | Résolution | Accès |
|--------|------------|--------|
| Sentinel-2 | 10m | Gratuit (Copernicus) |
| Landsat | 30m | Gratuit |
| Copernicus HUB | - | API |

### Annotation

- Images avec masques de nuages
- Labels : Nuage / Ciel clair / Partiellement nuageux

## Entraînement

```python
import tensorflow as tf
from tensorflow.keras import layers

def unet_model(input_shape=(256, 256, 3)):
    inputs = layers.Input(input_shape)
    
    # Encoder
    c1 = layers.Conv2D(64, 3, activation='relu', padding='same')(inputs)
    c1 = layers.Conv2D(64, 3, activation='relu', padding='same')(c1)
    p1 = layers.MaxPooling2D(2)(c1)
    
    # ... (plus de couches)
    
    # Decoder
    u6 = layers.Conv2DTranspose(64, 2, strides=2, padding='same')(c5)
    u6 = layers.concatenate([u6, c4])
    c6 = layers.Conv2D(64, 3, activation='relu', padding='same')(u6)
    
    outputs = layers.Conv2D(1, 1, activation='sigmoid')(c6)
    
    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    return model

# Entraîner
model = unet_model()
model.fit(train_images, train_masks, epochs=50, batch_size=16)
```

## Données pour Entraînement

| Source | Type | Taille |
|--------|------|--------|
| Sentinel-2 | RGB + NIR | ~10GB |
| Labels | Masques binaires | - |

## Prédiction

```python
def predict_cloud_cover(image_path: str) -> dict:
    """Prédit le % de couverture nuageuse"""
    img = load_img(image_path, target_size=(256, 256))
    mask = model.predict(img)
    
    cloud_percentage = (mask > 0.5).sum() / mask.size * 100
    return {
        'cloud_cover': cloud_percentage,
        'mask': mask,
        'recommendation': 'Favorable' if cloud_percentage < 30 else 'Défavorable'
    }
```

## Intégration avec le Chatbot

```python
def ask_about_weather(location: str) -> str:
    # 1. Obtenir coords GPS
    lat, lon = get_coords(location)
    
    # 2. Analyser images satellites (U-Net)
    cloud_cover = predict_cloud_cover(lat, lon)
    
    # 3. Obtenir prévisions (Open-Meteo)
    weather = get_weather(lat, lon)
    
    # 4. Générer réponse avec Ollama
    response = ollama.chat(
        model='llama3.2',
        prompt=f"La couverture nuageuse est de {cloud_cover}%. "
               f"La météo prévue: {weather}. "
               f"Conseils pour les cultures?"
    )
    return response
```

## Ressources

| Ressource | URL |
|-----------|-----|
| U-Net Paper | https://arxiv.org/abs/1505.04597 |
| Sentinel-2 | https://sentinel.esa.int/web/sentinel/home |
| TensorFlow | https://www.tensorflow.org |

---

*Module développé pour AgriAI - 2026*
