"""
Configuration et fixtures pour les tests AgriAI Backend.
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

# Ajouter le dossier backend au path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module")
def mock_ollama():
    """Mock du client Ollama pour éviter les dépendances externes."""
    with patch("api.ollama_client") as mock:
        mock.chat.return_value = {
            "message": {
                "content": "Le mil se sème de juin à juillet en Afrique de l'Ouest."
            }
        }
        yield mock


@pytest.fixture(scope="module")
def client(mock_ollama):
    """
    Client de test FastAPI avec Ollama mocké.
    Utilise le context manager pour déclencher correctement le lifespan FastAPI.
    """
    from api import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_weather():
    """Données météo de test."""
    return {
        "current": {
            "temperature_2m": 28.5,
            "relative_humidity_2m": 72.0,
            "precipitation": 0.0,
            "cloud_cover": 15.0,
            "weather_code": 0,
        }
    }


@pytest.fixture
def mock_weather_api(sample_weather):
    """Mock de l'API Open-Meteo."""
    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.json.return_value = sample_weather
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        yield mock_get


@pytest.fixture
def tmp_cache_db(tmp_path):
    """CacheStore sur une base SQLite temporaire (isolation de test)."""
    from cache_store import CacheStore
    db_path = str(tmp_path / "test_cache.db")
    # Forcer une nouvelle instance en effaçant le singleton
    CacheStore._instances.pop(db_path, None)
    store = CacheStore(db_path)
    yield store
    # Cleanup : supprimer l'instance du singleton après le test
    CacheStore._instances.pop(db_path, None)
