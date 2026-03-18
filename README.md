# 🌾 AgriAI — IA Agricole pour l'Afrique

> Projet d'intelligence artificielle pour aider les farmers d'Afrique de l'Ouest à prendre des décisions éclairées.

## Vision

Utiliser l'IA (Ollama + U-Net) pour :
- Analyser la couverture nuageuse via images satellites
- Prédire les précipitations
- Évaluer la qualité des sols
- Recommander les meilleures cultures selon le contexte local

## Architecture

```
├── backend/           # FastAPI + Ollama
├── mobile/           # Flutter app
├── data/             # Données climatiques
├── models/           # U-Net et autres modèles
└── docs/            # Documentation
```

## Stack

| Composant | Tech |
|-----------|------|
| Backend | FastAPI (Python) |
| LLM | Ollama (LLaMA/Qwen) |
| Vision | U-Net |
| DB | PostgreSQL + PostGIS |
| Data | Open-Meteo, Copernicus |
| Mobile | Flutter |

## Objectif

Aider les farmers africains avec des recommandations basées sur les données.

---

*2026 - Projet en développement*
