@echo off
REM ============================================================
REM AgriAI - Script de configuration mobile (Windows)
REM Compatible: Android Studio (Android)
REM ============================================================

echo.
echo ===================================================
echo  AgriAI - Configuration Mobile Windows
echo ===================================================
echo.

REM ── Vérification Flutter ─────────────────────────────────────────────────────

where flutter >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERREUR] Flutter non trouve.
    echo Installer depuis: https://docs.flutter.dev/get-started/install/windows
    pause
    exit /b 1
)
echo [OK] Flutter trouve

REM Afficher la version
flutter --version

echo.
echo [INFO] Initialisation du projet Flutter...

REM ── Création des fichiers natifs ──────────────────────────────────────────────

IF NOT EXIST android\ (
    IF NOT EXIST ios\ (
        echo [INFO] Création des fichiers natifs...

        REM Sauvegarder nos fichiers
        xcopy /E /I /Y lib\ ..\temp_lib\ >nul 2>&1
        copy pubspec.yaml ..\temp_pubspec.yaml >nul 2>&1

        REM Créer le projet Flutter
        flutter create . --org com.agriai --project-name agri_ai --platforms android,ios

        REM Restaurer nos fichiers
        xcopy /E /I /Y ..\temp_lib\ lib\ >nul 2>&1
        copy ..\temp_pubspec.yaml pubspec.yaml >nul 2>&1
        rmdir /S /Q ..\temp_lib 2>nul
        del ..\temp_pubspec.yaml 2>nul

        echo [OK] Projet Flutter cree
    )
) ELSE (
    echo [INFO] Projet deja initialise
)

REM ── Configuration Android ─────────────────────────────────────────────────────

echo.
echo [INFO] Configuration Android...

REM Créer assets
IF NOT EXIST assets\images\ mkdir assets\images
IF NOT EXIST assets\animations\ mkdir assets\animations
echo [OK] Dossiers assets crees

REM ── Installation des packages ─────────────────────────────────────────────────

echo.
echo [INFO] Installation packages Flutter...
flutter pub get
echo [OK] Packages installes

REM ── Résumé ────────────────────────────────────────────────────────────────────

echo.
echo ===================================================
echo  [OK] Configuration terminee !
echo ===================================================
echo.
echo  ANDROID (Android Studio) :
echo  --------------------------
echo  1. Ouvrir Android Studio
echo  2. File ^> Open ^> selectionner dossier 'mobile\'
echo  3. Attendre la sync Gradle
echo  4. Run ^> Run 'main.dart'
echo  Ou en ligne de commande: flutter run
echo.
echo  BACKEND (requis) :
echo  ------------------
echo  1. cd ..\backend
echo  2. pip install -r requirements.txt
echo  3. ollama pull llama3.2
echo  4. python api.py
echo.
echo  NOTE: Sur emulateur Android, le backend est accessible
echo        automatiquement via 10.0.2.2:8000
echo.
echo  Sur appareil physique, modifier dans:
echo  lib\services\api_service.dart
echo  _baseUrl = 'http://^<IP_DU_PC^>:8000'
echo.
pause
