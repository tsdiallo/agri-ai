# 🚀 Déploiement AgriAI

## Backend (FastAPI)

### Option 1: Railway (Gratuit)

```bash
# 1. Créer un compte sur railway.app
# 2. Connecter le repo GitHub
# 3. Configurer:
railway init
railway up
```

### Option 2: Render (Gratuit)

```bash
# 1. Créer un compte sur render.com
# 2. Connecter le repo
# 3. Settings:
#    - Build: pip install -r backend/requirements.txt
#    - Start: uvicorn backend.api:app --host 0.0.0.0 --port $PORT
```

### Option 3: VPS (DigitalOcean/Ry)

```bash
# Server (20-50$/mois)
# 1. Créer un droplet
# 2. Installer Docker
# 3. Déployer:
docker-compose up -d
```

---

## Configuration Backend

```yaml
# railway.json
{
  "build": {
    "builder": "NIXPACKS_PYTHON"
  },
  "deploy": {
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

---

## Frontend (Flutter Web)

```bash
# Builder l'app
cd mobile
flutter build web

# Déployer sur Firebase Hosting
firebase deploy

# OU Netlify
netlify deploy --prod --dir=build/web
```

---

## Variables d'Environnement

| Variable | Valeur |
|----------|--------|
| `OLLAMA_HOST` | http://localhost:11434 |
| `DATABASE_URL` | postgresql://... |
| `OPEN_METEO_API` | (gratuit) |

---

## Docker (Option Simple)

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_HOST=host.docker.internal:11434
    volumes:
      - ./backend:/app

  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama

volumes:
  ollama_data:
```

```bash
# Lancer
docker-compose up -d
```

---

## URLs de Production

| Service | URL |
|---------|-----|
| API | https://agriai-api.railway.app |
| App | https://agriai.web.app |

---

## Checklist Déploiement

- [ ] Ollama installé sur le serveur
- [ ] Modèle llama3.2 téléchargé
- [ ] Base de données PostgreSQL configurée
- [ ] Variables d'environnement configurées
- [ ] SSL/HTTPS activé
- [ ] Monitoring (logs, metrics)

---

*2026 - AgriAI Deployment Guide*
