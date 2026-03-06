# 📱 AgriAI - Guide Mobile (iOS & Android)

> Application Flutter testable sur **Xcode (macOS/iOS)** et **Android Studio (Windows/Android)**

---

## 🚀 Installation rapide

### 1. Prérequis

| Outil | Version | Lien |
|-------|---------|------|
| Flutter SDK | 3.19+ | [flutter.dev](https://docs.flutter.dev/get-started/install) |
| Dart | 3.2+ | Inclus avec Flutter |
| Android Studio | 2023.x+ | [developer.android.com](https://developer.android.com/studio) |
| Xcode | 15+ | App Store (macOS uniquement) |
| Git | 2.x | [git-scm.com](https://git-scm.com) |

### 2. Configurer le projet mobile

```bash
# macOS / Linux
cd mobile
chmod +x setup.sh
./setup.sh

# Windows
cd mobile
setup.bat
```

Le script :
1. Génère les fichiers natifs Android & iOS
2. Configure les permissions (localisation, micro)
3. Installe les packages Flutter

---

## 🤖 Android (Android Studio)

### Sur PC Windows ou macOS

```bash
# Ouvrir Android Studio
# File > Open > sélectionner le dossier agri-ai/mobile/

# Attendre la sync Gradle, puis Run > Run 'main.dart'
```

**En ligne de commande :**
```bash
cd mobile

# Lister les appareils disponibles
flutter devices

# Lancer sur émulateur
flutter run

# Build APK debug
flutter build apk --debug

# Build APK release (production)
flutter build apk --release
# → Fichier: build/app/outputs/flutter-apk/app-release.apk
```

### Créer un émulateur Android
1. Android Studio > **Device Manager** (icône téléphone)
2. **Create Device** > Pixel 7 > Android 14 API 34
3. **Finish** puis ▶️ pour démarrer

---

## 🍎 iOS (Xcode - macOS uniquement)

### Configuration initiale

```bash
cd mobile

# Installer les pods CocoaPods
cd ios && pod install && cd ..

# Ouvrir dans Xcode (IMPORTANT: utiliser .xcworkspace, pas .xcodeproj)
open ios/Runner.xcworkspace
```

### Dans Xcode

1. Sélectionner la target **Runner**
2. **Signing & Capabilities** :
   - Team: Votre Apple ID (compte gratuit suffit pour simulateur)
   - Bundle ID: `com.agriai.app`
3. Choisir simulateur (iPhone 15, iOS 17)
4. ▶️ **Run**

**En ligne de commande :**
```bash
# Lancer sur simulateur iOS
flutter run -d ios

# Lister les simulateurs disponibles
flutter devices

# Build iOS (sans signature, pour test CI)
flutter build ios --no-codesign
```

### Pour appareil physique iOS
1. Brancher l'iPhone
2. Faire confiance au Mac dans l'iPhone
3. Xcode > Signing > sélectionner votre compte Apple
4. ▶️ Run

---

## 🌐 Connexion Backend ↔ App

Le backend FastAPI doit être lancé séparément :

```bash
# Terminal 1: Démarrer le backend
cd backend
pip install -r requirements.txt
ollama pull llama3.2
python api.py
# → API disponible sur http://localhost:8000
```

### Adresses selon plateforme

| Plateforme | URL dans api_service.dart |
|-----------|--------------------------|
| Émulateur Android | `http://10.0.2.2:8000` ✅ (défaut) |
| Simulateur iOS | `http://127.0.0.1:8000` |
| Appareil physique | `http://<IP_LAN_DU_PC>:8000` |

**Changer l'URL** dans `mobile/lib/services/api_service.dart` :
```dart
static String _baseUrl = 'http://192.168.1.100:8000'; // Votre IP locale
```

**Trouver votre IP locale :**
```bash
# macOS / Linux
ifconfig | grep "inet "

# Windows
ipconfig
```

---

## 🧪 Tests

### Tests Flutter
```bash
cd mobile

# Tests unitaires et widgets
flutter test

# Tests avec coverage
flutter test --coverage

# Tests d'intégration (avec émulateur démarré)
flutter test integration_test/
```

### Tests Backend
```bash
cd backend
pip install -r requirements_dev.txt
pytest tests/ -v
```

---

## 📱 Fonctionnalités de l'App

### 🗺️ Onglet Carte
- Carte OpenStreetMap interactive
- **7 villes** avec marqueurs météo animés
- Tap sur marqueur → popup avec détails
- Bouton "Demander conseil" → ouvre le chat

### 💬 Onglet AgriBot
- Chat avec l'IA agricole (Ollama + llama3.2)
- Suggestions rapides (Quand semer, Météo, etc.)
- Bouton voix 🔊 pour écouter les réponses
- Support **Français 🇫🇷**, **Wolof 🇸🇳**, **Anglais 🇬🇧**

### 🌱 Onglet Cultures
- Sélection de ville avec météo actuelle
- Recommandations de cultures selon la météo
- Alertes (canicule, sécheresse, etc.)
- Calendrier agricole (mil, arachide, sorgho, riz, maïs)

---

## 🏗️ Structure du projet mobile

```
mobile/
├── lib/
│   ├── main.dart                    # Point d'entrée
│   ├── theme/
│   │   └── app_theme.dart           # Thème noir/or AgriAI
│   ├── models/
│   │   ├── weather_model.dart       # Modèle météo
│   │   └── chat_message.dart        # Modèle message chat
│   ├── services/
│   │   ├── api_service.dart         # Appels API backend
│   │   ├── location_service.dart    # GPS
│   │   └── tts_service.dart         # Synthèse vocale
│   ├── screens/
│   │   ├── home_screen.dart         # Navigation principale
│   │   ├── map_screen.dart          # Carte interactive
│   │   ├── chat_screen.dart         # Chatbot AgriBot
│   │   └── recommend_screen.dart    # Recommandations cultures
│   └── widgets/
│       ├── weather_marker.dart      # Marqueurs animés carte
│       ├── chat_bubble.dart         # Bulles de chat
│       └── weather_card.dart        # Carte météo
├── test/
│   ├── widget_test.dart             # Tests widgets
│   └── api_service_test.dart        # Tests service API
├── integration_test/
│   └── app_test.dart                # Tests d'intégration
├── pubspec.yaml                     # Dépendances Flutter
├── setup.sh                         # Script config macOS/Linux
└── setup.bat                        # Script config Windows
```

---

## 📦 Dépendances principales

| Package | Rôle |
|---------|------|
| `flutter_map` | Carte OpenStreetMap |
| `flutter_riverpod` | State management |
| `http` | Appels API |
| `geolocator` | GPS |
| `flutter_tts` | Synthèse vocale |
| `lottie` | Animations |
| `shared_preferences` | Stockage local |

---

## 🐛 Problèmes courants

### "Gradle build failed"
```bash
cd mobile/android
./gradlew clean
cd ..
flutter clean && flutter pub get
```

### "CocoaPods not found" (iOS)
```bash
sudo gem install cocoapods
cd mobile/ios && pod install
```

### "No connected device"
```bash
flutter doctor  # Diagnostic complet
flutter emulators --launch <emulator_id>
```

### App ne se connecte pas au backend
- Vérifier que `python api.py` est lancé
- Émulateur Android → utiliser `10.0.2.2:8000`
- Simulateur iOS → utiliser `127.0.0.1:8000`
- Appareil réel → utiliser l'IP LAN du PC

---

**Fait avec ❤️ pour les farmers d'Afrique de l'Ouest** 🇸🇳
