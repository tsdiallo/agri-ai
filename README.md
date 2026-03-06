# 🌾 AgriAI - Assistant Vocal pour Farmers

> **L'IA agricole accessible à tous les farmers d'Afrique de l'Ouest**

---

## 🎯 Le Problème

- La plupart des farmers au Sénégal sont **analphabètes**
- Ils ont besoin de **conseils pratiques** en wolof
- Ils n'ont pas accès à des informations sur la météo, les semis, les récoltes

## 💡 Notre Solution

Un **assistant vocal** qui :
- ✅ Donne des conseils en **voix** (français + wolof)
- ✅ Dit **quand semer**, **quoi cultiver**, **comment**
- ✅ Envoie des **alertes** (pluie, chaleur, parasites)
- ✅ Donne une **todo list** quotidienne
- ✅ Fonctionne **sans internet** (offline)

---

## 💰 Abonnement

| Plan | Prix |
|------|------|
| **Farmer** | **5000 XOF/mois** |

**Tout est inclus :**
- Conseils quotidiens (voix + texte)
- Alertes météo
- Todo list
- Prédictions semis/récolte
- Support par voix

---

## 🎨 Design Premium

| Couleur | Usage |
|---------|-------|
| Noir `#0A0A0A` | Fond principal |
| Blanc `#FFFFFF` | Texte |
| Or `#D4AF37` | Accents, boutons |

**Sobre, moderne, élégant** ✨

---

## 🎙️ Fonctionnalités

### 1. Assistant Vocal
- **Voix** : Français + Wolof
- **Texte** : Optionnel
- **Offline** : Fonctionne sans internet

### 2. Prédictions Agricoles
- **Quand semer** : Date optimale
- **Quelle semence** : Mil, sorgho, arachide
- **Quel engrais** : Quantité selon sol
- **Risques** : Maladies, sécheresse

### 3. Todo List Quotidienne
```
✅ AUJOURD'HUI:
1. Préparer le terrain
2. Acheter semences
3. Arroser

⚠️ SURVEILLER:
- Pluie demain
```

### 4. Alertes Automatiques
| Alerte | Action |
|--------|--------|
| 🌧️ Pluie | Reporter semis |
| 🔥 Canicule | Arroser |
| 🦟 Parasites | Traiter |

---

## 🏗️ Architecture Technique

```
                    FARMER
                        │
           ┌──────────┴──────────┐
           │   WHATSAPP / APPEL   │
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
│  └─────────────┘  └────────────────┘  │
└────────────────┬────────────────────────┘
                 │
    ┌────────────┼────────────┐
    ▼            ▼            ▼
OPEN-METEO   COPERNICUS   FAO/ISRIC
(Météo)      (Satellites)  (Sols)
```

---

## 📁 Structure du Projet

```
agri-ai/
├── README.md              # Ce fichier
├── GETTING_STARTED.md    # Guide de démarrage
├── DEPLOY.md            # Guide de déploiement
├── MOBILE_SETUP.md      # Guide iOS & Android ← NOUVEAU
├── backend/
│   ├── api.py           # API FastAPI
│   ├── agrichat.py     # Chatbot CLI
│   ├── requirements.txt
│   ├── requirements_dev.txt # Dev/test
│   └── tests/           # Tests pytest
│       ├── test_api.py
│       ├── test_weather.py
│       └── test_unet.py
├── data/
│   ├── collect_weather.py    # Collecte météo
│   ├── free-data-sources.md # Sources données
│   └── pipeline-usage.md    # Pipeline données
├── models/
│   ├── unet.md         # Spécifications U-Net
│   └── unet.py         # Implémentation U-Net ← NOUVEAU
├── mobile/              # App Flutter iOS & Android ← NOUVEAU
│   ├── lib/
│   │   ├── main.dart
│   │   ├── theme/
│   │   ├── models/
│   │   ├── services/
│   │   ├── screens/
│   │   └── widgets/
│   ├── test/
│   ├── integration_test/
│   ├── setup.sh         # macOS/Linux
│   └── setup.bat        # Windows
├── .github/
│   └── workflows/       # CI/CD GitHub Actions ← NOUVEAU
│       ├── backend_ci.yml
│       └── flutter_ci.yml
└── ui/
    └── map-chat-interface.md # Spécifications UI
```

---

## 🚀 Installation

### Prérequis

| Logiciel | Version |
|----------|---------|
| Python | 3.10+ |
| Ollama | Dernière version |
| Git | 2.x |

### Étape 1: Cloner le projet

```bash
git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai
```

### Étape 2: Installer Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Télécharger le modèle
ollama pull llama3.2
```

### Étape 3: Installer les dépendances

```bash
cd backend
pip install -r requirements.txt
```

### Étape 4: Lancer l'API

```bash
python api.py
```

L'API sera disponible sur `http://localhost:8000`

### Étape 5: Tester le chatbot

```bash
# CLI
python agrichat.py

# Ou via API
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Quand semer le mil?"}'
```

---

## 📡 API Endpoints

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/` | GET | Welcome |
| `/health` | GET | Status |
| `/weather/{city}` | GET | Météo |
| `/chat` | POST | Chatbot |
| `/recommend/{city}` | GET | Recommandations |
| `/predict/{lat}/{lon}` | GET | Prédictions |

---

## 🔧 Configuration

### Variables d'environnement

```bash
# .env
OLLAMA_HOST=http://localhost:11434
DATABASE_URL=postgresql://user:pass@localhost:5432/agriai
```

---

## 💰 Coût

| Composant | Coût |
|-----------|------|
| Ollama (local) | Gratuit |
| Open-Meteo | Gratuit |
| Copernicus | Gratuit |
| **Total** | **0€/mois** |

---

## 🤝 Contribuer

1. Fork le projet
2. Créer une branche (`git checkout -b feature/AmazingFeature`)
3. Commit (`git commit -m 'Add AmazingFeature'`)
4. Push (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

---

## 📞 Contact

| Canal | Contact |
|-------|---------|
| Email | contact@agriai.sn |
| WhatsApp | +221 XX XXX XXXX |

---

## 📋 License

MIT License - Voir LICENSE pour plus de détails.

---

**Fait avec ❤️ pour les farmers d'Afrique de l'Ouest** 🇸🇳

---

*Version: 2.0*
*Dernière mise à jour: Mars 2026*
