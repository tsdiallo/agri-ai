# 🚀 Guide : Lancer AgriAI sur iOS Simulator (Xcode - macOS)

> Guide pas-à-pas pour tester l'app Flutter + backend FastAPI sur votre Mac

---

## VUE D'ENSEMBLE

Vous aurez **2 terminaux** ouverts en même temps :
- **Terminal A** → Backend Python (FastAPI)
- **Terminal B** → App Flutter (iOS Simulator)

---

## ÉTAPE 1 — Vérifier les outils installés

Ouvrez un terminal et tapez ces commandes une par une :

```bash
# Vérifier Xcode Command Line Tools
xcode-select --version
# ✅ doit afficher: xcode-select version 2XXX

# Vérifier Flutter
flutter --version
# ✅ doit afficher: Flutter 3.x.x

# Vérifier Python
python3 --version
# ✅ doit afficher: Python 3.10+

# Vérifier Ollama (pour le chatbot IA)
ollama --version
# ✅ doit afficher: ollama version 0.x
```

**Si un outil manque :**
```bash
# Flutter → https://docs.flutter.dev/get-started/install/macos
# Ollama  → https://ollama.com/download/mac
# Python3 → préinstallé sur macOS (sinon: brew install python)
```

---

## ÉTAPE 2 — Cloner et entrer dans le projet

```bash
cd ~/Desktop
git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai
```

*(si vous avez déjà cloné, faites juste `cd ~/Desktop/agri-ai`)*

---

## ÉTAPE 3 — TERMINAL A : Démarrer le Backend

```bash
# Aller dans le dossier backend
cd ~/Desktop/agri-ai/backend

# Créer un environnement virtuel Python (recommandé)
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt

# Télécharger le modèle IA (5 min, ~2GB, une seule fois)
ollama pull llama3.2

# ▶️ LANCER LE BACKEND
python api.py
```

**✅ Vous devez voir :**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Tester que ça fonctionne** (dans un autre terminal ou navigateur) :
```bash
curl http://127.0.0.1:8000/
# ✅ Doit répondre: {"message":"AgriAI API - Welcome!","version":"1.0.0"}

curl http://127.0.0.1:8000/weather/dakar
# ✅ Doit afficher la météo de Dakar
```

> ⚠️ **NE PAS fermer ce terminal** — le backend doit rester actif !

---

## ÉTAPE 4 — TERMINAL B : Préparer l'App Flutter

Ouvrez un **nouveau terminal** (Cmd+T ou nouvelle fenêtre) :

```bash
cd ~/Desktop/agri-ai/mobile

# Donner les droits au script
chmod +x setup.sh

# Lancer le script de configuration (génère iOS + Android, ~3 min)
./setup.sh
```

**Le script va :**
1. Créer les fichiers natifs iOS (`ios/`) et Android (`android/`)
2. Configurer les permissions localisation / micro dans `Info.plist`
3. Installer tous les packages Flutter

**✅ Le script se termine avec :**
```
✅ Configuration terminée !
```

**Puis installer les pods CocoaPods (requis pour iOS) :**
```bash
cd ios
pod install
cd ..
```

Si `pod` n'est pas installé :
```bash
sudo gem install cocoapods
cd ios && pod install && cd ..
```

---

## ÉTAPE 5 — Vérifier les simulateurs disponibles

```bash
# Lister les simulateurs iOS
flutter devices
```

**✅ Vous devriez voir quelque chose comme :**
```
iPhone 15 Pro (simulator) • 00008110-... • ios • iOS 17.x
iPhone 15 (simulator)     • 00008120-... • ios • iOS 17.x
```

**Si aucun simulateur :**
1. Ouvrir **Xcode**
2. Menu **Window > Devices and Simulators**
3. Onglet **Simulators** > bouton **+** en bas
4. Choisir **iPhone 15** + **iOS 17** > **Create**

---

## ÉTAPE 6 — ▶️ Lancer l'App sur iOS Simulator

```bash
# Depuis le dossier mobile/
cd ~/Desktop/agri-ai/mobile

# Lancer sur iOS (Flutter choisit automatiquement le simulateur)
flutter run

# Ou choisir un simulateur spécifique
flutter run -d "iPhone 15"
```

**Première compilation : 2-3 minutes** (normal !)

**✅ Vous devriez voir :**
```
Launching lib/main.dart on iPhone 15 in debug mode...
Running Xcode build...
Build complete.
Syncing files to device iPhone 15...
```

L'app s'ouvre dans le simulateur iOS.

---

## ÉTAPE 7 — Tester les fonctionnalités

### Onglet Carte 🗺️
- La carte OpenStreetMap doit s'afficher
- Des marqueurs météo apparaissent sur Dakar, Bamako, etc.
- Tapez sur un marqueur → popup météo

### Onglet AgriBot 💬
- Tapez : `Quand semer le mil ?`
- Appuyez sur le bouton Envoyer
- **Si la réponse arrive** → backend OK ✅
- **Si erreur rouge** → problème backend (voir Dépannage)

### Onglet Cultures 🌱
- Sélectionnez "Dakar" dans le menu
- Recommandations de cultures s'affichent

---

## DÉPANNAGE

### ❌ "Connection refused" dans l'app

L'URL backend est incorrecte. Vérifiez `mobile/lib/services/api_service.dart` :

```dart
// Pour iOS Simulator : doit être 127.0.0.1
static String _baseUrl = 'http://127.0.0.1:8000';
```

### ❌ "CocoaPods not installed"

```bash
sudo gem install cocoapods
cd ~/Desktop/agri-ai/mobile/ios
pod install
```

### ❌ "No simulators found"

```bash
# Ouvrir le simulateur manuellement
open -a Simulator
# Puis relancer: flutter run
```

### ❌ "Xcode build failed"

```bash
cd ~/Desktop/agri-ai/mobile
flutter clean
flutter pub get
cd ios && pod install && cd ..
flutter run
```

### ❌ Backend démarre pas ("ModuleNotFoundError")

```bash
cd ~/Desktop/agri-ai/backend
source venv/bin/activate   # activer l'env virtuel
pip install -r requirements.txt
python api.py
```

### ❌ Ollama non trouvé

```bash
# Télécharger Ollama sur ollama.com/download/mac
# Puis:
ollama serve &    # démarrer le serveur Ollama
ollama pull llama3.2
```

---

## RÉSUMÉ EXPRESS (commandes dans l'ordre)

```bash
# === TERMINAL A (backend) ===
cd ~/Desktop/agri-ai/backend
source venv/bin/activate   # ou: python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2       # seulement la 1ère fois
python api.py              # ← LAISSER OUVERT

# === TERMINAL B (app) ===
cd ~/Desktop/agri-ai/mobile
./setup.sh                 # seulement la 1ère fois
cd ios && pod install && cd ..   # seulement la 1ère fois
flutter run                # ← LANCER L'APP
```

---

## Ouvrir dans Xcode (optionnel)

Si vous voulez déboguer via l'IDE Xcode :

```bash
cd ~/Desktop/agri-ai/mobile
open ios/Runner.xcworkspace   # ← .xcworkspace PAS .xcodeproj !
```

Dans Xcode :
1. En haut à gauche : sélectionnez **iPhone 15 Simulator**
2. Bouton ▶️ **Run** (ou `Cmd+R`)

---

*Version: Mars 2026 — AgriAI* 🌾
