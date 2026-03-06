# 🌾 AgriAI — Assistant Agricole pour l'Afrique de l'Ouest

> **L'IA agricole accessible à tous les farmers — iOS, Android, et Web**

---

## 📋 Table des matières

- [Le Problème](#-le-problème)
- [Notre Solution](#-notre-solution)
- [Démarrage rapide](#-démarrage-rapide)
- [App Mobile](#-app-mobile-ios--android)
- [Backend API](#-backend-api)
- [Tests](#-tests)
- [Structure du projet](#-structure-du-projet)
- [API Endpoints](#-api-endpoints)
- [Architecture](#-architecture)
- [Guides détaillés](#-guides-détaillés)
- [Contribuer](#-contribuer)

---

## 🎯 Le Problème

- La plupart des farmers au Sénégal sont **analphabètes**
- Ils ont besoin de **conseils pratiques** en wolof et français
- Ils n'ont pas accès aux informations météo, semis, récoltes

## 💡 Notre Solution

Une **app mobile + assistant vocal** qui :
- ✅ Carte interactive avec **météo en temps réel** pour 7 villes
- ✅ Chatbot **AgriBot** (français / wolof / anglais) avec voix
- ✅ **Recommandations de cultures** selon la météo
- ✅ **Alertes** pluie, canicule, parasites
- ✅ **Calendrier agricole** (mil, arachide, sorgho, riz, maïs)

---

## 🚀 Démarrage rapide

> Vous avez besoin de **2 terminaux** ouverts en même temps.

### Terminal A — Lancer le Backend

```bash
git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai/backend

# Environnement virtuel Python
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# Installer les dépendances
pip install -r requirements.txt

# Télécharger le modèle IA (une seule fois, ~2 Go)
ollama pull llama3.2

# Lancer l'API
python api.py
# → API disponible sur http://127.0.0.1:8000
```

Tester que le backend fonctionne :
```bash
curl http://127.0.0.1:8000/
# {"message":"AgriAI API - Welcome!","version":"1.0.0"}

curl http://127.0.0.1:8000/weather/dakar
# {"city":"dakar","temperature":28.5,...}
```

### Terminal B — Lancer l'App Mobile

```bash
cd agri-ai/mobile

# macOS/Linux — configure iOS + Android (première fois)
chmod +x setup.sh && ./setup.sh

# Windows
setup.bat

# Installer les pods iOS
cd ios && pod install && cd ..

# Lancer sur iOS Simulator (macOS)
flutter run

# Lancer sur Android Emulator (Windows ou macOS)
flutter run -d android
```

---

## 📱 App Mobile (iOS & Android)

### Fonctionnalités

| Écran | Description |
|-------|-------------|
| 🗺️ **Carte** | Carte OpenStreetMap avec marqueurs météo animés pour 7 villes |
| 💬 **AgriBot** | Chat IA avec synthèse vocale, suggestions rapides |
| 🌱 **Cultures** | Recommandations + calendrier agricole selon la météo |

### Ouvrir dans Xcode (iOS)

```bash
cd mobile
open ios/Runner.xcworkspace
# Sélectionner iPhone Simulator → ▶️ Run
```

### Ouvrir dans Android Studio (Android)

```
File → Open → sélectionner le dossier agri-ai/mobile/
Attendre la sync Gradle → ▶️ Run
```

### URL Backend selon la plateforme

Modifier `mobile/lib/services/api_service.dart` :

```dart
// iOS Simulator (défaut)
static String _baseUrl = 'http://127.0.0.1:8000';

// Android Emulator
static String _baseUrl = 'http://10.0.2.2:8000';

// Appareil physique (remplacer par votre IP LAN)
static String _baseUrl = 'http://192.168.1.100:8000';
```

---

## 🔧 Backend API

### Prérequis

| Outil | Version | Installation |
|-------|---------|--------------|
| Python | 3.10+ | [python.org](https://python.org) |
| Ollama | Dernière | [ollama.com](https://ollama.com/download) |
| Git | 2.x | [git-scm.com](https://git-scm.com) |

### Endpoints

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/` | GET | Bienvenue |
| `/health` | GET | Statut serveur + Ollama |
| `/weather/{city}` | GET | Météo en temps réel |
| `/chat` | POST | Chatbot IA agricole |
| `/recommend/{city}` | GET | Recommandations de cultures |

### Villes supportées

`dakar` · `bamako` · `abidjan` · `ouagadougou` · `niamey` · `thies` · `saint-louis`

### Exemple d'appel API

```bash
# Météo Dakar
curl http://127.0.0.1:8000/weather/dakar

# Chat avec AgriBot
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Quand semer le mil?", "latitude": 14.69, "longitude": -17.44}'

# Recommandations
curl http://127.0.0.1:8000/recommend/dakar
```

### Docker (déploiement rapide)

```bash
docker-compose up -d
# Backend + Ollama démarrés automatiquement
```

---

## 🧪 Tests

### Backend (pytest)

```bash
cd backend
pip install -r requirements_dev.txt
pytest tests/ -v
# 48 passed, 1 skipped
```

### App Flutter

```bash
cd mobile
flutter test                        # Tests unitaires + widgets
flutter test integration_test/      # Tests d'intégration (simulateur requis)
```

### CI/CD GitHub Actions

Chaque push déclenche automatiquement :
- **backend_ci.yml** → pytest + coverage + lint ruff
- **flutter_ci.yml** → analyse statique + tests + build APK + build iOS

---

## 📁 Structure du projet

```
agri-ai/
├── README.md                  # Ce fichier
├── DEPLOY.md                  # Guide de déploiement complet
├── GUIDE_XCODE_IOS.md         # Guide iOS Simulator pas-à-pas
├── MOBILE_SETUP.md            # Setup Flutter iOS & Android
├── GETTING_STARTED.md         # Démarrage rapide backend
├── Dockerfile                 # Image Docker backend
├── docker-compose.yml         # Backend + Ollama
│
├── backend/
│   ├── api.py                 # API FastAPI (météo, chat, recommandations)
│   ├── agrichat.py            # Chatbot CLI
│   ├── requirements.txt       # Dépendances production
│   ├── requirements_dev.txt   # Dépendances test/dev
│   └── tests/
│       ├── conftest.py        # Fixtures pytest
│       ├── test_api.py        # Tests API (23 tests)
│       ├── test_weather.py    # Tests collecte météo (14 tests)
│       └── test_unet.py       # Tests U-Net (11 tests)
│
├── mobile/                    # App Flutter iOS & Android
│   ├── lib/
│   │   ├── main.dart          # Point d'entrée
│   │   ├── theme/             # Thème noir #0A0A0A / or #D4AF37
│   │   ├── models/            # WeatherModel, ChatMessage
│   │   ├── services/          # API, GPS, synthèse vocale
│   │   ├── screens/           # Carte, Chat, Cultures
│   │   └── widgets/           # Marqueurs, bulles, cartes météo
│   ├── test/                  # Tests unitaires Flutter
│   ├── integration_test/      # Tests d'intégration
│   ├── setup.sh               # Script config macOS/Linux
│   └── setup.bat              # Script config Windows
│
├── models/
│   ├── unet.py                # Modèle U-Net (analyse nuageuse satellite)
│   └── unet.md                # Spécifications
│
├── data/
│   ├── collect_weather.py     # Collecte météo automatique
│   └── free-data-sources.md  # Sources de données gratuites
│
└── .github/
    └── workflows/
        ├── backend_ci.yml     # CI backend Python
        └── flutter_ci.yml     # CI Flutter + build iOS/Android
```

---

## 🏗️ Architecture

```
                    FARMER
                       │
          ┌────────────┴────────────┐
          │   App Mobile (Flutter)   │
          │   iOS / Android          │
          └────────────┬────────────┘
                       │ HTTP
                       ▼
        ┌──────────────────────────────┐
        │      FASTAPI BACKEND         │
        │  ┌──────────┐ ┌──────────┐  │
        │  │  Ollama  │ │  TTS     │  │
        │  │ llama3.2 │ │  (Voix)  │  │
        │  └──────────┘ └──────────┘  │
        │  ┌──────────┐ ┌──────────┐  │
        │  │  U-Net   │ │Calendrier│  │
        │  │(Nuages)  │ │ Agricole │  │
        │  └──────────┘ └──────────┘  │
        └──────────────┬───────────────┘
                       │
           ┌───────────┼───────────┐
           ▼           ▼           ▼
       OPEN-METEO  COPERNICUS  FAO/ISRIC
       (Météo)     (Satellites) (Sols)
```

---

## 🎨 Design

| Couleur | Hex | Usage |
|---------|-----|-------|
| Noir | `#0A0A0A` | Fond principal |
| Or | `#D4AF37` | Accents, boutons, titres |
| Blanc | `#FFFFFF` | Texte |

---

## 💰 Coût infrastructure

| Composant | Coût |
|-----------|------|
| Ollama (local) | Gratuit |
| Open-Meteo API | Gratuit |
| Flutter | Gratuit |
| GitHub Actions | Gratuit |
| **Total** | **0 €/mois** |

---

## 📖 Guides détaillés

| Guide | Description |
|-------|-------------|
| [`DEPLOY.md`](DEPLOY.md) | Déploiement iOS TestFlight, Android Play Store, Docker, cloud |
| [`GUIDE_XCODE_IOS.md`](GUIDE_XCODE_IOS.md) | iOS Simulator + Xcode pas-à-pas |
| [`MOBILE_SETUP.md`](MOBILE_SETUP.md) | Setup Flutter (macOS + Windows) |
| [`GETTING_STARTED.md`](GETTING_STARTED.md) | Démarrage backend rapide |

---

## 🤝 Contribuer

```bash
git checkout -b feature/ma-feature
git commit -m "feat: description"
git push origin feature/ma-feature
# Ouvrir une Pull Request
```

---

## 📞 Contact

| Canal | Contact |
|-------|---------|
| Email | contact@agriai.sn |
| WhatsApp | +221 XX XXX XXXX |

---

## 📋 Licence

MIT — voir `LICENSE`

---

**Fait avec ❤️ pour les farmers d'Afrique de l'Ouest** 🇸🇳

*Version 3.0 — Mars 2026*
