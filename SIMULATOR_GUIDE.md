# 📱 Lancer AgriAI sur le Simulateur iPhone (macOS)

Guide complet pour lancer l'application Flutter sur l'iPhone 16e depuis ton MacBook.

---

## 🚨 ÉTAPE 0 — Générer le dossier `ios/` (obligatoire, une seule fois)

Le dossier `mobile/ios/` n'est pas dans le repo. Il doit être généré sur ton Mac.

```bash
cd agri-ai/mobile

# Génère les fichiers natifs iOS (et Android si besoin)
flutter create --platforms=ios .
```

> Cette commande crée `mobile/ios/`, `mobile/android/`, etc. sans écraser ton code Dart.
> Elle ne prend que quelques secondes.

Après ça, vérifie :
```bash
ls mobile/
# Tu dois voir : android/  ios/  lib/  pubspec.yaml  ...
```

---

## ✅ Prérequis

### 1. Xcode installé (minimum Xcode 15)
```bash
xcode-select --install
xcodebuild -version
```

### 2. Flutter installé (minimum 3.27)
```bash
flutter --version
flutter doctor
```

### 3. CocoaPods installé
```bash
sudo gem install cocoapods
pod --version
```

---

## 🚀 Étapes pour lancer l'application

### Étape 1 — Récupérer les dépendances Flutter
```bash
cd agri-ai/mobile
flutter pub get
```

### Étape 2 — Installer les dépendances iOS (CocoaPods)
```bash
cd ios
pod install
cd ..
```

> Première fois : 2–5 minutes. Obligatoire après chaque `flutter pub get`.

### Étape 3 — Ouvrir le simulateur iPhone 16e

**Via terminal :**
```bash
open -a Simulator
```
Puis dans l'app Simulator : `File > Open Simulator > iOS 26 > iPhone 16e`

**Ou directement :**
```bash
xcrun simctl boot "iPhone 16e"
open -a Simulator
```

### Étape 4 — Lancer l'application
```bash
flutter run
```

Flutter détecte automatiquement le simulateur ouvert. Pour cibler un device précis :
```bash
flutter devices                  # liste tous les devices
flutter run -d "iPhone 16e"      # lance sur l'iPhone 16e
```

---

## ⚡ Lancer depuis VS Code

1. Ouvre VS Code dans `mobile/`
2. Clique sur le sélecteur de device en bas à droite
3. Choisis **iPhone 16e (simulator)**
4. `F5` ou **Run > Start Debugging**

---

## 🔄 Raccourcis utiles en cours de dev

| Touche | Action |
|--------|--------|
| `r` | Hot reload |
| `R` | Hot restart |
| `q` | Quitter |

---

## 🐛 Résolution de problèmes

### `No devices found`
```bash
open -a Simulator
flutter devices   # vérifie qu'il apparaît
```

### `pod install` échoue
```bash
cd ios
pod repo update
pod install --repo-update
```

### Erreur build Xcode
```bash
flutter clean
flutter pub get
cd ios && pod install && cd ..
flutter run
```

### `Unable to boot device`
```bash
xcrun simctl erase "iPhone 16e"
xcrun simctl boot "iPhone 16e"
```

### Deployment target trop bas (`flutter_tts`, `geolocator`)
Ouvre `ios/Runner.xcworkspace` dans Xcode :
- **Runner > Build Settings > iOS Deployment Target** → mettre `14.0`

---

## 🌐 Backend (optionnel)

```bash
# À la racine du projet, dans un autre terminal
./start.sh

# API : http://localhost:8000  (déjà configuré dans ApiService)
```

---

## 📋 Checklist complète

- [ ] `flutter create --platforms=ios .` exécuté dans `mobile/`
- [ ] Xcode installé et configuré
- [ ] `flutter pub get` dans `mobile/`
- [ ] `pod install` dans `mobile/ios/`
- [ ] Simulateur iPhone 16e ouvert
- [ ] `flutter run` dans `mobile/`
