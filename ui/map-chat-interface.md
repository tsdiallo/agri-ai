# Feature: Carte Interactive avec Animation + Chat Multilingue

## Vision

Une carte interactive qui montre les conditions météorologiques en temps réel avec des animations + un chatbot qui répond en français et wolof.

---

## Interface Utilisateur

```
┌────────────────────────────────────────────────────────────┐
│  🌾 AgriAI - Assistant Agricole                            │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │                                                    │   │
│  │              🗺️ CARTE INTERACTIVE                 │   │
│  │                                                    │   │
│  │   [Dakar] ☀️ 25°C                                 │   │
│  │        ☁️ ☁️ ⚡️                                    │   │
│  │    animationnee en temps reel                     │   │
│  │                                                    │   │
│  │   [Bamako] 🌧️ 28°C                               │   │
│  │                                                    │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  🗓️ 选择 une date: [Aujourd'hui ▼]                      │
│                                                            │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  💬 CHATBOT                                                │
│  ┌────────────────────────────────────────────────────┐   │
│  │ Farmer: Когда dois-je planter le mil?               │   │
│  │                                                    │   │
│  │ 🤖 AgriBot:                                       │   │
│  │ Selon les données, la meilleure période est         │   │
│  │ maintenant! Il n'y a que 20% de nuages.          │   │
│  │                                                    │   │
│  │ 🇸🇳 (Wolof):                                      │   │
│  │ Best time naka! Mbirama nga kèri...               │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │ Tapez votre question...                       [Envoyer]│
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  [🌍 FR] [🇸🇳 WO] [🇬🇧 EN]                                 │
└────────────────────────────────────────────────────────────┘
```

---

## Composants de la Carte

### Animations Météo

| Condition | Animation |
|-----------|-----------|
| ☀️ Soleil | Particules soleil qui brillent |
| ⛅ Nuageux | Nuages qui flottent |
| 🌧️ Pluie | Gouttes qui tombent |
| ⚡ Orage | Éclairs + pluie |
| 💨 Vent | Nuages qui bougent vite |

### Implémentation (Flutter)

```dart
// Carte avec animations
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_weather_animations/weather_animations.dart';

class AgriMap extends StatefulWidget {
  @override
  Widget build(BuildContext context) {
    return FlutterMap(
      options: MapOptions(
        initialCenter: LatLng(14.6925, -17.4467), // Dakar
        initialZoom: 6,
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        ),
        // Marqueurs avec animations
        MarkerLayer(
          markers: [
            Marker(
              point: LatLng(14.6925, -17.4467),
              width: 80,
              height: 80,
              child: WeatherAnimation(
                type: WeatherType.sunny,
                size: 60,
              ),
            ),
            Marker(
              point: LatLng(12.6392, -8.0029), // Bamako
              width: 80,
              height: 80,
              child: WeatherAnimation(
                type: WeatherType.rainy,
                size: 60,
              ),
            ),
          ],
        ),
      ],
    );
  }
}
```

---

## Chatbot Multilingue

### Langues Supportées

| Code | Langue | Exemple |
|------|--------|---------|
| fr | Français | "Quand planter le mil?" |
| wo | Wolof | "D何时 planter le mil?" |
| en | Anglais | "When to plant millet?" |

### Réponse Bilingue

```python
def generate_response(question: str, lang: str) -> dict:
    """
    Génère une réponse dans la langue demandée
    """
    # Obtenir données météo
    weather = get_weather()
    
    # Prompt pour Ollama
    if lang == "fr":
        prompt = f"""Réponds en français.
Données météo: {weather}
Question: {question}
Réponse courte et pratique."""
    
    elif lang == "wo":
        prompt = f"""Anse in Wolof (français peut être utilisé aussi).
Données météo: {weather}
Question: {question}
Réponse courte."""
    
    # Appeler Ollama
    response = ollama.chat(
        model='llama3.2',
        messages=[
            {"role": "system", "content": PROMPT_SYSTEM},
            {"role": "user", "content": prompt}
        ]
    )
    
    return {
        "fr": response_fr,
        "wo": translate_to_wolof(response_fr),
        "weather": weather,
        "sources": ["Open-Meteo", "Copernicus"]
    }
```

### API Endpoint

```python
@app.post("/chat")
def chat_multilingual(request: ChatRequest):
    """Chat avec réponses multilingues"""
    
    response = generate_response(
        question=request.message,
        lang=request.lang  # fr, wo, en
    )
    
    return {
        "answer": {
            "fr": response["fr"],
            "wo": response["wo"]
        },
        "weather": response["weather"],
        "map_url": f"/map/{request.lat}/{request.lon}"
    }
```

---

## Fonctionnalités de la Carte

### Interactions

| Action | Description |
|--------|-------------|
| **Zoom** | Pincer pour zoomer |
| **Déplacer** | Glisser pour déplacer |
| **Cliquer** | Voir les détails d'une ville |
| **Filtrer** | Par date, par type |

### Données Affichées

| Donnée | Source |
|--------|--------|
| Température | Open-Meteo |
| Humidité | Open-Meteo |
| Précipitations | Open-Meteo |
| Couverture nuageuse | U-Net (Sentinel-2) |
| Végétation (NDVI) | NASA MODIS |

---

## Design Responsive

### Mobile

```
┌─────────────────┐
│  AgriAI    🌾   │
├─────────────────┤
│  ┌───────────┐  │
│  │   carte   │  │
│  │  (60%)    │  │
│  └───────────┘  │
│                 │
│  [💬 Chat] 📍  │
├─────────────────┤
│ Questions...  [➤]│
└─────────────────┘
```

### Tablette

```
┌────────────────────────────┐
│  AgriAI              🌾   │
├────────────┬───────────────┤
│            │               │
│   CARTE   │     CHAT      │
│   (60%)   │    (40%)      │
│            │               │
├────────────┴───────────────┤
│ [FR] [WO] [EN]  📍 Localiser│
└────────────────────────────┘
```

---

## Stack Technique

| Composant | Technologie |
|-----------|-------------|
| Carte | flutter_map + OpenStreetMap |
| Animations | flutter_weather_animations |
| Chat | Ollama (local) |
| Backend | FastAPI |
| State | Riverpod |

---

## Priorité

**P1** - Critical pour l'UX

---

*Feature spec - AgriAI*
