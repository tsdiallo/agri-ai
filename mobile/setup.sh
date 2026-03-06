#!/bin/bash
# ============================================================
# AgriAI - Script de configuration mobile (macOS / Linux)
# Compatible: Xcode (iOS) + Android Studio (Android)
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}🌾 AgriAI - Configuration Mobile${NC}"
echo "=================================================="

# ── Vérifications préalables ──────────────────────────────────────────────────

check_command() {
    if ! command -v "$1" &>/dev/null; then
        echo -e "${RED}❌ '$1' non trouvé. $2${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ $1 trouvé${NC}"
}

echo ""
echo "📋 Vérification des prérequis..."
check_command flutter "Installer depuis: https://docs.flutter.dev/get-started/install"
check_command git "Installer depuis: https://git-scm.com"

# Vérifier version Flutter
FLUTTER_VERSION=$(flutter --version | head -1)
echo "   $FLUTTER_VERSION"

# ── Initialisation du projet Flutter ─────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "🔧 Initialisation du projet Flutter..."

# Si les dossiers Android/iOS n'existent pas, créer le projet
if [ ! -d "android" ] || [ ! -d "ios" ]; then
    echo "   Création des fichiers natifs Android & iOS..."

    # Sauvegarder nos fichiers source
    mkdir -p /tmp/agri_ai_backup
    cp -r lib/ /tmp/agri_ai_backup/ 2>/dev/null || true
    cp pubspec.yaml /tmp/agri_ai_backup/ 2>/dev/null || true

    # Créer le projet Flutter (génère android/ et ios/)
    flutter create . \
        --org com.agriai \
        --project-name agri_ai \
        --description "AgriAI - Assistant Agricole Afrique de l'Ouest" \
        --platforms android,ios

    # Restaurer nos fichiers sources
    cp -r /tmp/agri_ai_backup/lib/. lib/
    cp /tmp/agri_ai_backup/pubspec.yaml pubspec.yaml
    rm -rf /tmp/agri_ai_backup

    echo -e "${GREEN}   ✅ Projet Flutter créé${NC}"
else
    echo "   Projet déjà initialisé (android/ et ios/ existants)"
fi

# ── Configuration Android ─────────────────────────────────────────────────────

echo ""
echo "🤖 Configuration Android..."

ANDROID_MANIFEST="android/app/src/main/AndroidManifest.xml"
if [ -f "$ANDROID_MANIFEST" ]; then
    # Ajouter permissions si absentes
    if ! grep -q "ACCESS_FINE_LOCATION" "$ANDROID_MANIFEST"; then
        sed -i.bak '/<manifest/a\    <uses-permission android:name="android.permission.INTERNET"/>\
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>\
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>\
    <uses-permission android:name="android.permission.RECORD_AUDIO"/>' "$ANDROID_MANIFEST"
        rm -f "$ANDROID_MANIFEST.bak"
        echo -e "${GREEN}   ✅ Permissions Android ajoutées${NC}"
    else
        echo "   Permissions déjà présentes"
    fi
fi

# Définir minSdkVersion à 21 (Android 5.0)
GRADLE_APP="android/app/build.gradle"
if [ -f "$GRADLE_APP" ] && grep -q "minSdkVersion" "$GRADLE_APP"; then
    sed -i.bak 's/minSdkVersion [0-9]*/minSdkVersion 21/g' "$GRADLE_APP"
    rm -f "$GRADLE_APP.bak"
    echo -e "${GREEN}   ✅ minSdkVersion=21 (Android 5+)${NC}"
fi

# ── Configuration iOS ─────────────────────────────────────────────────────────

echo ""
echo "🍎 Configuration iOS..."

INFO_PLIST="ios/Runner/Info.plist"
if [ -f "$INFO_PLIST" ]; then
    if ! grep -q "NSLocationWhenInUseUsageDescription" "$INFO_PLIST"; then
        # Insérer avant </dict> final
        sed -i.bak '/<\/dict>/i\
\    <key>NSLocationWhenInUseUsageDescription<\/key>\
\    <string>AgriAI utilise votre position pour afficher la météo locale<\/string>\
\    <key>NSLocationAlwaysUsageDescription<\/key>\
\    <string>AgriAI utilise votre position pour des alertes météo<\/string>\
\    <key>NSMicrophoneUsageDescription<\/key>\
\    <string>AgriAI utilise le microphone pour les commandes vocales<\/string>\
\    <key>NSSpeechRecognitionUsageDescription<\/key>\
\    <string>AgriAI utilise la reconnaissance vocale pour vous aider<\/string>' "$INFO_PLIST"
        rm -f "$INFO_PLIST.bak"
        echo -e "${GREEN}   ✅ Permissions iOS ajoutées (Info.plist)${NC}"
    else
        echo "   Permissions déjà présentes"
    fi
fi

# ── Assets ────────────────────────────────────────────────────────────────────

echo ""
echo "📁 Création dossiers assets..."
mkdir -p assets/images assets/animations
echo -e "${GREEN}   ✅ assets/ créé${NC}"

# ── Installation des dépendances ──────────────────────────────────────────────

echo ""
echo "📦 Installation des packages Flutter..."
flutter pub get
echo -e "${GREEN}   ✅ Packages installés${NC}"

# ── Résumé ────────────────────────────────────────────────────────────────────

echo ""
echo "=================================================="
echo -e "${GREEN}✅ Configuration terminée !${NC}"
echo ""
echo "📱 Prochaines étapes :"
echo ""
echo "  ANDROID (Android Studio / PC Windows ou Mac) :"
echo "  ─────────────────────────────────────────────"
echo "  1. Ouvrir Android Studio"
echo "  2. File > Open > sélectionner le dossier 'mobile/'"
echo "  3. Ou: flutter run (avec émulateur démarré)"
echo "  4. Ou: flutter build apk --release"
echo ""
echo "  iOS (Xcode - macOS uniquement) :"
echo "  ─────────────────────────────────"
echo "  1. Ouvrir Xcode: open ios/Runner.xcworkspace"
echo "  2. Sélectionner simulateur ou appareil réel"
echo "  3. Ou: flutter run -d ios"
echo "  4. Pour signer: Xcode > Runner > Signing & Capabilities"
echo ""
echo "  BACKEND (requis pour l'app) :"
echo "  ─────────────────────────────"
echo "  1. cd ../backend"
echo "  2. pip install -r requirements.txt"
echo "  3. ollama pull llama3.2"
echo "  4. python api.py"
echo ""
echo "⚠️  Sur appareil physique Android:"
echo "   Changer l'URL dans lib/services/api_service.dart:"
echo "   _baseUrl = 'http://<IP_DE_VOTRE_PC>:8000'"
echo ""
