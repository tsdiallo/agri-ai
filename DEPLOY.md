# 🚀 Guide de Déploiement AgriAI

> Déploiement du backend Python + app mobile iOS/Android

---

## Table des matières

| Guide | Cible |
|-------|-------|
| [1. Développement local](#1-développement-local) | Test sur votre Mac/PC |
| [2. Backend en production](#2-backend-en-production) | Serveur cloud |
| [3. App iOS — TestFlight](#3-app-ios--testflight) | iPhone réel via TestFlight |
| [4. App Android — APK/Play Store](#4-app-android--apkplay-store) | Android réel |
| [5. Docker tout-en-un](#5-docker-tout-en-un) | Serveur Linux |

---

## 1. Développement local

### macOS — iOS Simulator + Xcode

```bash
# Terminal A — Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2
python api.py
# → http://127.0.0.1:8000

# Terminal B — App Flutter
cd mobile
./setup.sh              # Première fois uniquement
flutter run             # Lance sur iOS Simulator
```

### Windows — Android Emulator + Android Studio

```bat
REM Terminal A — Backend
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2
python api.py

REM Terminal B — App Flutter
cd mobile
setup.bat               REM Première fois uniquement
flutter run             REM Lance sur émulateur Android
```

> **URL Backend selon plateforme** (`mobile/lib/services/api_service.dart`) :
> - iOS Simulator → `http://127.0.0.1:8000` (defaut actuel)
> - Android Emulator → `http://10.0.2.2:8000`
> - Appareil physique → `http://<IP_LAN_DU_PC>:8000`

---

## 2. Backend en production

### Option A — Docker (recommande)

```bash
# Depuis la racine du projet
docker-compose up -d

# Verifier
curl http://localhost:8000/health
```

Les fichiers `Dockerfile` et `docker-compose.yml` sont a la racine.

### Option B — Railway (gratuit, 5 min)

```bash
npm install -g @railway/cli
railway login
railway init
railway up
# URL publique generee automatiquement
```

Variables sur railway.app :
```
OLLAMA_HOST=http://localhost:11434
```

### Option C — Render (gratuit)

Sur [render.com](https://render.com) -> New Web Service :
- **Root directory:** `backend`
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn api:app --host 0.0.0.0 --port $PORT`

### Option D — VPS (Ubuntu 22.04)

```bash
apt update && apt install -y python3 python3-pip curl git
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2

git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai/backend
pip install -r requirements.txt
uvicorn api:app --host 0.0.0.0 --port 8000
```

---

## 3. App iOS — TestFlight

> Prerequis : compte Apple Developer (99$/an) + Mac avec Xcode 15+

### Etape 1 — Configurer la signature dans Xcode

```bash
cd mobile
open ios/Runner.xcworkspace
```

Dans Xcode :
1. Cliquer sur **Runner** (panneau gauche)
2. Onglet **Signing & Capabilities**
3. **Team** -> votre compte Apple Developer
4. **Bundle Identifier** -> `com.agriai.app`

### Etape 2 — Mettre a jour l'URL backend

Dans `mobile/lib/services/api_service.dart` :
```dart
static String _baseUrl = 'https://votre-api.railway.app'; // URL production
```

### Etape 3 — Build IPA

```bash
cd mobile
flutter build ipa --release
# Fichier : build/ios/ipa/agri_ai.ipa
```

Ou via Xcode : **Product -> Archive -> Distribute App -> App Store Connect**

### Etape 4 — Distribuer via TestFlight

1. [appstoreconnect.apple.com](https://appstoreconnect.apple.com)
2. **Mon app -> TestFlight -> Ajouter testeurs**
3. Les testeurs recoivent un email avec lien d'installation

---

## 4. App Android — APK/Play Store

### Distribution directe APK (plus simple)

```bash
cd mobile
flutter build apk --release
# Fichier : build/app/outputs/flutter-apk/app-release.apk
```

Partagez l'APK par WhatsApp ou lien direct — ideal pour les farmers.

### Signer l'APK (obligatoire pour Play Store)

```bash
# 1. Creer la cle de signature (une seule fois)
keytool -genkey -v \
  -keystore mobile/android/app/agri-ai-key.jks \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -alias agri-ai

# 2. Creer mobile/android/key.properties
echo "storePassword=MOT_DE_PASSE" >  mobile/android/key.properties
echo "keyPassword=MOT_DE_PASSE"   >> mobile/android/key.properties
echo "keyAlias=agri-ai"           >> mobile/android/key.properties
echo "storeFile=agri-ai-key.jks"  >> mobile/android/key.properties

# 3. Build bundle pour Play Store
cd mobile
flutter build appbundle --release
# Fichier : build/app/outputs/bundle/release/app-release.aab
```

### Publication Play Store

1. Compte Google Play Console (25$ unique)
2. **Creer une app -> Uploader le .aab**
3. Remplir description + captures d'ecran
4. Soumettre (~3 jours de revision)

---

## 5. Docker tout-en-un

```bash
# Demarrer backend + Ollama
docker-compose up -d

# Voir les logs
docker-compose logs -f api

# Arreter
docker-compose down
```

Test :
```bash
curl http://localhost:8000/
curl http://localhost:8000/weather/dakar
```

---

## Variables d'environnement

Creer `backend/.env` :
```bash
OLLAMA_HOST=http://localhost:11434
```

---

## Checklist

### Backend
- [ ] `python api.py` lance (ou Docker)
- [ ] `curl http://127.0.0.1:8000/health` repond OK
- [ ] Ollama + llama3.2 installes

### iOS (TestFlight)
- [ ] Xcode Signing configure
- [ ] URL backend production dans `api_service.dart`
- [ ] `flutter build ipa --release` reussi
- [ ] App Store Connect -> TestFlight uploade

### Android (APK direct)
- [ ] `flutter build apk --release` reussi
- [ ] APK teste sur appareil physique
- [ ] Partage aux testeurs

---

## Voir aussi

| Fichier | Contenu |
|---------|---------|
| `GUIDE_XCODE_IOS.md` | Guide detaille iOS Simulator pas-a-pas |
| `MOBILE_SETUP.md` | Setup initial Flutter iOS et Android |
| `GETTING_STARTED.md` | Demarrage rapide backend |

---

*AgriAI - Mars 2026*
