# Guide de démarrage - AgriAI

## Prérequis

| Logiciel | Version min | Lien |
|----------|-------------|------|
| Docker Desktop | 24+ | [docs.docker.com](https://docs.docker.com/get-docker/) |
| Git | - | - |
| Flutter *(optionnel, app mobile)* | 3.2+ | [flutter.dev](https://flutter.dev/docs/get-started/install) |

---

## Installation (une seule fois)

```bash
git clone https://github.com/tsdiallo/agri-ai.git
cd agri-ai
chmod +x start.sh
```

---

## Lancement

### Tout lancer en une commande

```bash
./start.sh
```

Ce script démarre automatiquement :
- **Ollama** — le modèle LLM `llama3.2` (téléchargé au 1er lancement)
- **Backend FastAPI** — l'API sur le port 8000

### Avec l'app mobile Flutter

```bash
./start.sh --mobile
```

Lance en plus l'application Flutter sur ton émulateur ou téléphone connecté.

---

## Accès aux services

| Service | URL |
|---------|-----|
| API Backend | http://localhost:8000 |
| Documentation API (Swagger) | http://localhost:8000/docs |
| Ollama LLM | http://localhost:11434 |

---

## Commandes utiles

```bash
./start.sh            # Lancer backend + Ollama
./start.sh --mobile   # Lancer backend + Ollama + Flutter
./start.sh --stop     # Arrêter tous les services
./start.sh --logs     # Voir les logs en temps réel
./start.sh --reset    # Tout supprimer et repartir de zéro
```

---

## Tester l'API

```bash
# Vérifier que l'API est en ligne
curl http://localhost:8000/health

# Météo d'une ville
curl http://localhost:8000/weather/dakar

# Recommandations de cultures
curl http://localhost:8000/recommend/dakar

# Poser une question au chatbot
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Quand planter le mil a Dakar ?"}'
```

---

## Endpoints API

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/` | Page d'accueil |
| GET | `/health` | Statut de l'API |
| GET | `/weather/{ville}` | Météo d'une ville |
| POST | `/chat` | Poser une question |
| GET | `/recommend/{ville}` | Recommandations cultures |

---

## Villes supportées

Dakar · Bamako · Abidjan · Ouagadougou · Niamey · Thiès · Saint-Louis

---

## Problèmes fréquents

**Docker n'est pas lancé**
```
[ERREUR] Docker n'est pas lancé.
```
Lance Docker Desktop puis réessaie.

**Le backend ne démarre pas**
```bash
./start.sh --logs   # Voir ce qui bloque
```

**Repartir de zéro (containers corrompus)**
```bash
./start.sh --reset
./start.sh
```

**Port 8000 déjà utilisé**
```bash
# Trouver et tuer le processus qui bloque
lsof -i :8000
kill -9 <PID>
```

---

*AgriAI — Développé par Sadou*
