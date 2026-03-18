# 🤖 Chatbot Ollama - AgriAI

## Description

Chatbot qui répond aux farmers en français/wolof avec des conseils agricoles basés sur les données météo et sols.

## Fonctionnalités

- 💬 Questions-réponses en français/wolof
- 🌤️ Données météo en temps réel
- 🌱 Recommandations de cultures
- 📊 Analyse de sols

## Installation

```bash
# Installer Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Télécharger le modèle
ollama pull llama3.2

# Lancer le serveur
ollama serve
```

## Utilisation

```python
from ollama import Client

client = Client(host='http://localhost:11434')

def ask_farmer(question: str) -> str:
    response = client.chat(
        model='llama3.2',
        messages=[
            {
                'role': 'system',
                'content': '''Tu es un assistant agricole expert pour les farmers d'Afrique de l'Ouest.
Tu donnes des conseils en français ou en wolof.
Tu utilises les données météo et sols pour adviser.
Sois concis et pratique.'''
            },
            {'role': 'user', 'content': question}
        ]
    )
    return response['message']['content']

# Exemple
print(ask_farmer("Quand dois-je planter le mil cette année?"))
```

## Prompt Système

```
Tu es un assistant agricole expert pour les farmers d'Afrique de l'Ouest.
Tu as accès aux données :
- Météo (température, précipitations, humidité)
- Couverture nuageuse
- Qualité des sols
- Prévisions météo

Ton rôle :
1. Répondre aux questions des farmers
2. Donner des conseils pratiques
3. Recommander des cultures selon la saison
4. Alerter en cas de conditions météorologiques dangereuses

Langues : Français, Wolof
Style : Simple, pratique, encourageant
```

## Intégration API Météo

```python
import requests

def get_weather(lat: float, lon: float) -> dict:
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,precipitation,relative_humidity_2m"
    return requests.get(url).json()
```

## Endpoints FastAPI

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/chat` | POST | Poser une question |
| `/weather` | GET | Météo actuelle |
| `/recommend` | POST | Recommander une culture |

## À venir

- [ ] RAG avec données locales
- [ ] Fine-tuning sur données africaines
- [ ] Support audio (voix)

---

*Module développé pour AgriAI - 2026*
