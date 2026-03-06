# 📱 Lancer AgriAI sur le Simulateur iPhone (macOS)

Guide complet pour lancer l'application Flutter sur l'iPhone 16e (ou tout autre simulateur iOS) depuis ton MacBook.

---

## ✅ Prérequis

### 1. Xcode installé
```bash
xcode-select --install
```
Vérifie la version (minimum Xcode 15) :
```bash
xcode-select -p
xcodebuild -version
```

### 2. Flutter installé
```bash
flutter --version   # doit afficher 3.27+ pour éviter les warnings
flutter doctor      # vérifie que tout est OK
```

### 3. CocoaPods installé
```bash
sudo gem install cocoapods
pod --version
```

---

## 🚀 Étapes pour lancer l'application

### Étape 1 — Ouvrir un terminal dans le dossier mobile
```bash
cd /chemin/vers/agri-ai/mobile
```

### Étape 2 — Récupérer les dépendances Flutter
```bash
flutter pub get
```

### Étape 3 — Installer les dépendances iOS (CocoaPods)
```bash
cd ios
pod install
cd ..
```
> Si c'est la première fois, ça peut prendre 2–5 minutes.

### Étape 4 — Lister les simulateurs disponibles
```bash
flutter devices
```
Tu verras quelque chose comme :
```
iPhone 16e (simulator) • <DEVICE_ID> • ios • com.apple.CoreSimulator...
```

### Étape 5 — Ouvrir le simulateur iPhone 16e
**Option A — Via Xcode :**
```
Xcode > Open Developer Tool > Simulator
```
Puis dans le Simulator : `File > Open Simulator > iOS 26 > iPhone 16e`

**Option B — Via terminal :**
```bash
open -a Simulator
xcrun simctl boot "iPhone 16e"
```

### Étape 6 — Lancer l'application
```bash
flutter run
```
Flutter détecte automatiquement le simulateur ouvert et lance l'app.

**Pour choisir un device spécifique :**
```bash
flutter run -d "iPhone 16e"
```

---

## ⚡ Lancer depuis VS Code

1. Ouvre VS Code dans le dossier `mobile/`
2. En bas à droite, clique sur le sélecteur de device
3. Choisis **iPhone 16e (simulator)**
4. Appuie sur `F5` ou clique sur **Run > Start Debugging**

---

## 🔄 Commandes utiles pendant le dev

| Touche | Action |
|--------|--------|
| `r`    | Hot reload (rechargement rapide) |
| `R`    | Hot restart (redémarre l'app) |
| `q`    | Quitter |
| `d`    | Détacher (app reste ouverte) |

---

## 🐛 Résolution de problèmes courants

### Erreur : `No devices found`
```bash
open -a Simulator    # Ouvre le simulateur manuellement
flutter devices      # Vérifie qu'il apparaît
```

### Erreur : `pod install` échoue
```bash
cd ios
pod repo update
pod install --repo-update
cd ..
```

### Erreur : `Unable to boot device`
```bash
xcrun simctl erase "iPhone 16e"   # Reset le simulateur
xcrun simctl boot "iPhone 16e"
```

### Erreur build iOS : `Xcode build failed`
```bash
flutter clean
flutter pub get
cd ios && pod install && cd ..
flutter run
```

### Erreur : `flutter_tts` ne compile pas
Vérifie que le target iOS est bien configuré dans Xcode :
- Ouvre `ios/Runner.xcworkspace` dans Xcode
- Dans **Runner > Build Settings > iOS Deployment Target**, mets `12.0` ou plus

---

## 🌐 Backend API (optionnel pour les données réelles)

L'app fonctionne même sans backend (mode erreur gracieux).
Pour les données météo réelles, lance le backend :

```bash
# Dans un autre terminal, à la racine du projet
./start.sh

# Frontend web : http://localhost:3000
# API Backend  : http://localhost:8000
```

Sur le simulateur iOS, `127.0.0.1:8000` est l'adresse correcte (déjà configurée dans `ApiService`).

---

## 📋 Checklist rapide

- [ ] Xcode installé et ouvert au moins une fois
- [ ] `flutter doctor` sans erreurs critiques
- [ ] `flutter pub get` dans `mobile/`
- [ ] `pod install` dans `mobile/ios/`
- [ ] Simulateur iPhone 16e ouvert
- [ ] `flutter run` dans `mobile/`
