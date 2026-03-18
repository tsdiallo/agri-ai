# 🚀 Guide de Démarrage - AgriAI

## Prérequis

| Logiciel | Installation |
|----------|-------------|
| Python | 3.10+ |
| Ollama | [ollama.com](https://ollama.com) |
| Git | - |

## Installation

### 1. Cloner le projet

```bash
git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai
```

### 2. Installer Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows (WSL)
```

### 3. Télécharger le modèle

```bash
ollama pull llama3.2
```

### 4. Installer les dépendances

```bash
cd backend
pip install -r requirements.txt
```

---

## Utilisation

### Option 1: CLI Chatbot

```bash
python backend/agrichat.py
```

**Exemple:**
```
🌾 AgriBot - Assistant agricole pour l'Afrique de l'Ouest
Tapez 'quit' pour quitter

Vous: Quand dois-je planter le mil?
AgriBot: Le mil se plante...
```

### Option 2: API FastAPI

```bash
# Lancer le serveur
cd backend
python api.py

# L'API sera disponible sur http://localhost:8000
```

**Endpoints:**

| Endpoint | Description |
|---------|-------------|
| `GET /` | Welcome |
| `GET /health` | Vérifier status |
| `GET /weather/{city}` | Météo d'une ville |
| `POST /chat` | Poser une question |
| `GET /recommend/{city}` | Recommandations cultures |

**Exemples:**

```bash
# Météo à Dakar
curl http://localhost:8000/weather/dakar

# Recommandations
curl http://localhost:8000/recommend/dakar

# Chat
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Quand planter le mil?"}'
```

---

## Collecte de données météo

### Lancer la collecte

```bash
python data/collect_weather.py
```

Cela collectera les données pour :
- Dakar
- Bamako
- Abidjan
- Ouagadougou
- Niamey
- Thiès
- Saint-Louis

---

## Villes supportées

| Ville | Latitude | Longitude |
|-------|----------|-----------|
| Dakar | 14.6925 | -17.4467 |
| Bamako | 12.6392 | -8.0029 |
| Abidjan | 5.3600 | -4.0083 |
| Ouagadougou | 12.3714 | -1.5197 |
| Niamey | 13.5127 | 2.1126 |
| Thiès | 14.7954 | -16.9281 |
| Saint-Louis | 16.0179 | -16.4896 |

---

## Prochaines étapes

- [ ] Ajouter plus de villes
- [ ] Intégrer U-Net pour analyse satellite
- [ ] Ajouter le support wolof
- [ ] Créer l'app mobile Flutter
- [ ] Déployer sur un serveur

---

## Coût

| Composant | Coût |
|-----------|------|
| Ollama (local) | Gratuit |
| Open-Meteo | Gratuit |
| Serveur (optionnel) | 20-50€/mois |

**Total: ~20-50€/mois** (si hébergé)

---

*AgriAI - Développé avec 💥 par Sadou*
