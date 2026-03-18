# 🌾 AgriAI - Assistant Agricole Intelligent pour l'Afrique

> **Version 2.0** - Après feedback utilisateurs

## 🎯 Problème

La plupart des farmers au Sénégal sont **analphabètes**. Ils ont besoin de :
- **Voix** (pas de texte)
- **Réponses simples** en wolof/français
- **Actions concrètes** à faire

---

## 💡 Solution

Un assistant vocal qui donne des **conseils pratiques** et des **todo lists** quotidiennes.

---

## 🗣️ 1. VOIX (TTS Open Source)

| Technologie | Description |
|------------|-------------|
| **Coqui TTS** | Open source, voix françaises |
| **Piper** | Rapide, offline |
| **Windows Speech** | Gratuit |

### Implémentation

```python
# backend/tts.py
from TTS.api import TTS

# Voix française
tts = TTS(model_name="tts_models/fr/css10", gpu=False)

def speak_french(text: str, output_file: str):
    """Génère un fichier audio en français"""
    tts.tts_to_file(text=text, file_path=output_file)

def speak_wolof(text: str, output_file: str):
    """Génère un fichier audio en wolof"""
    # Traduire d'abord
    text_wo = translate_to_wolof(text)
    tts.tts_to_file(text=text_wo, file_path=output_file)

# API
@app.get("/speak/{text}")
def speak_text(text: str, lang: str = "fr"):
    """Retourne un fichier audio"""
    audio_file = f"/tmp/{uuid.uuid4()}.wav"
    
    if lang == "wo":
        speak_wolof(text, audio_file)
    else:
        speak_french(text, audio_file)
    
    return FileResponse(audio_file, media_type="audio/wav")
```

---

## 🌱 2. PRÉDICTIONS AGRICOLES

### Ce que le farmer doit savoir

| Information | Description |
|-------------|-------------|
| **Quand semer** | Date optimale selon saison + météo |
| **Quelle semence** | Type recommandé (mil, sorgho, arachide) |
| **Quel engrais** | Quantité selon sol |
| **Risques** | Maladies, sécheresse, inondations |
| **Quand récolter** | Date estimée |

### API Prédictions

```python
@app.get("/predict/cultivation/{lat}/{lon}")
def predict_cultivation(lat: float, lon: float):
    """Prédit quoi cultiver"""
    
    # 1. Obtenir données
    weather = get_weather(lat, lon, days=30)
    soil = get_soil_data(lat, lon)
    historical = get_historical_yields(lat, lon)
    
    # 2. Analyser
    planting_season = analyze_planting_season(weather, historical)
    recommended_crops = recommend_crops(soil, weather)
    risks = identify_risks(weather, soil)
    
    # 3. Générer recommandations
    return {
        "when_to_plant": planting_season,
        "seeds_to_use": recommended_crops,
        "fertilizer": get_fertilizer_advice(soil),
        "risks": risks,
        "harvest_date": estimate_harvest(planting_season),
        "todo_list": generate_todo_list(planting_season, risks)
    }
```

---

## 📋 3. TODO LIST QUOTIDIENNE

### Format Simple

```
📅 JOUR 1 - 15 Mars 2026

✅ À FAIRE AUJOURD'HUI:
1. 🌱 Préparer le terrain pour le mil
2. 💧 Arroser le matin (si pas de pluie)
3. 🔍 Vérifier是否有虫害

⚠️ À SURVEILLER:
- Prévisions pluie dans 3 jours
- Risque chaleur demain

📅 JOUR 2 - 16 Mars 2026
...
```

### Génération Automatique

```python
def generate_todo_list(cultivation_plan: dict, weather: dict) -> list:
    """Génère une todo list basée sur les conditions"""
    
    todos = []
    
    # Jour 1
    todos.append({
        "day": 1,
        "tasks": [
            {"task": "Préparer le terrain", "done": False},
            {"task": "Acheter semences", "done": False},
            {"task": "Vérifier engrais", "done": False}
        ],
        "weather_forecast": weather["day1"],
        "alerts": []
    })
    
    # Jour 2-7 (semaine)
    for day in range(2, 8):
        todos.append({
            "day": day,
            "tasks": [
                {"task": "Arroser le matin", "done": False}
            ],
            "weather_forecast": weather[f"day{day}"],
            "alerts": check_alerts(weather, day)
        })
    
    return todos
```

---

## ⚠️ 4. SYSTÈME D'ALERTES

### Types d'Alertes

| Alerte | Priorité | Action |
|--------|----------|--------|
| 🌧️ Pluie attendue | Haute | Reporter semis |
| 🔥 Canicule | Haute | Arroser |
| 🦟 Parasites | Moyenne | Traiter |
| 💧 Sécheresse | Haute | Irrigation |
| 🌊 Inondation | Critique | Protéger |

### Notification

```python
def send_alert(farmer_phone: str, alert: dict):
    """Envoie une alerte par WhatsApp ou appel"""
    
    message = f"""
⚠️ ALERTE {alert['type']}
    
{alert['message']}
    
📋 Action: {alert['action']}
"""
    
    # Envoyer par WhatsApp (API)
    send_whatsapp(farmer_phone, message)
    
    # OU appeler et lire (TTS)
    call_and_read(farmer_phone, message)
```

---

## 📱 5. INTERFACE VOCALE

### Flux Utilisateur

```
┌─────────────────────────────────────────┐
│         APPEL ENTRANT                   │
│    (WhatsApp ou appel vocal)            │
└────────────────┬────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────┐
│         AGRONOMISTE VIRTUEL              │
│         (Ollama + TTS)                  │
│                                         │
│ "Bonjour! Je suis AgriBot.             │
│  Que voulez-vous savoir?"               │
└────────────────┬────────────────────────┘
                 │
        ┌────────┴────────┐
        ▼                 ▼
┌───────────────┐  ┌───────────────┐
│ Météo du jour │  │ Quand semer?  │
│ "Il fera..."  │  │ "Semez le..."│
└───────┬───────┘  └───────┬───────┘
        │                 │
        ▼                 ▼
┌─────────────────────────────────────────┐
│         RÉPONSE VOCALE                  │
│         (Coqui TTS)                    │
└─────────────────────────────────────────┘
```

---

## 🏗️ Architecture Finale

```
                    FARMER
                        │
           ┌──────────┴──────────┐
           │    WHATSAPP / APPEL   │
           │    (Interface VOCALE)  │
           └──────────┬────────────┘
                        │
                        ▼
┌─────────────────────────────────────────┐
│            FASTAPI BACKEND                │
│  ┌─────────────┐  ┌────────────────┐  │
│  │  OLLAMA     │  │   TTS (Coqui)  │  │
│  │  (Chat)     │  │   (Voix)       │  │
│  └─────────────┘  └────────────────┘  │
│  ┌─────────────┐  ┌────────────────┐  │
│  │  PRÉDICTIONS│  │  TODO LISTS   │  │
│  │  (ML)       │  │  (Actions)     │  │
│  └─────────────┘  └────────────────┘  │
└────────────────┬────────────────────────┘
                 │
    ┌────────────┼────────────┐
    ▼            ▼            ▼
OPEN-METEO   COPERNICUS   FAO/ISRIC
(Météo)      (Satellites)  (Sols)
```

---

## 📋 Checklist Farmer (Exemple)

```
🌾 RIC - Mardi 15 Mars

═══════════════════════════════
✅ AUJOURD'HUI
═══════════════════════════════

🌱 TRAVAUX
[ ] Préparer le terrain (matin)
[ ] Acheter 10kg semences mil
[ ] Appliquer engrais NPK

💧 EAU
[ ] Arroser si pas pluie

⚠️ SURVEILLER
- 🌧️ Pluie prévue jeudi
- 🔥 Chaleur demain

═══════════════════════════════
📅 DEMAIN
═══════════════════════════════

[ ] Semer le mil si pluie
[ ] Vérifier levée
```

---

## 💰 Modèle Économique

| Service | Prix | Cible |
|---------|------|--------|
| **SMS alerts** | 50 XOF/mois | Tous |
| **Appel hebdo** | 200 XOF/mois | Premium |
| **Consultation** | 500 XOF | À la demande |

---

## 🎯 Priorités

| Feature | Importance |
|---------|------------|
| 🎙️ **Voix (TTS)** | **CRITIQUE** - analphabètes |
| 📋 **Todo list** | **CRITIQUE** - actions concrètes |
| 🌧️ **Alertes** | **HAUTE** - risques |
| 🌍 **Prédictions** | **HAUTE** - quand semer |
| 💬 **Chat vocal** | **MOYENNE** - WhatsApp |

---

## Prochaine Étape

1. Ajouter TTS (Coqui) au backend
2. Créer système de todo lists
3. Ajouter prédictions agricoles
4. Interface WhatsApp vocal

---

*AgriAI v2.0 - Pour les farmers analphabètes*
