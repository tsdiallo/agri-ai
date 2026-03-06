"""
Tests de l'API FastAPI AgriAI.
Lance avec: cd backend && pytest tests/ -v
"""

import pytest
from unittest.mock import patch, MagicMock


class TestRoot:
    def test_root_retourne_welcome(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "AgriAI" in data["message"]
        assert "version" in data

    def test_root_version(self, client):
        response = client.get("/")
        assert response.json()["version"] == "1.0.0"


class TestHealth:
    def test_health_retourne_status(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_health_ollama_champ(self, client):
        response = client.get("/health")
        assert "ollama" in response.json()


class TestWeather:
    def test_weather_dakar(self, client, mock_weather_api):
        response = client.get("/weather/dakar")
        assert response.status_code == 200
        data = response.json()
        assert data["city"] == "dakar"
        assert "temperature" in data
        assert "humidity" in data
        assert "precipitation" in data
        assert "cloud_cover" in data

    def test_weather_bamako(self, client, mock_weather_api):
        response = client.get("/weather/bamako")
        assert response.status_code == 200

    def test_weather_abidjan(self, client, mock_weather_api):
        response = client.get("/weather/abidjan")
        assert response.status_code == 200

    def test_weather_ouagadougou(self, client, mock_weather_api):
        response = client.get("/weather/ouagadougou")
        assert response.status_code == 200

    def test_weather_niamey(self, client, mock_weather_api):
        response = client.get("/weather/niamey")
        assert response.status_code == 200

    def test_weather_thies(self, client, mock_weather_api):
        response = client.get("/weather/thies")
        assert response.status_code == 200

    def test_weather_saint_louis(self, client, mock_weather_api):
        response = client.get("/weather/saint-louis")
        assert response.status_code == 200

    def test_weather_ville_inconnue_retourne_404(self, client):
        response = client.get("/weather/paris")
        assert response.status_code == 404
        assert "non trouvée" in response.json()["detail"]

    def test_weather_units_presentes(self, client, mock_weather_api):
        response = client.get("/weather/dakar")
        data = response.json()
        assert "units" in data
        assert data["units"]["temperature"] == "°C"
        assert data["units"]["humidity"] == "%"

    def test_weather_case_insensitive(self, client, mock_weather_api):
        response = client.get("/weather/DAKAR")
        assert response.status_code == 200

    def test_weather_api_erreur_retourne_500(self, client):
        with patch("requests.get", side_effect=Exception("timeout")):
            response = client.get("/weather/dakar")
            assert response.status_code == 500


class TestChat:
    def test_chat_message_simple(self, client, mock_weather_api, mock_ollama):
        response = client.post(
            "/chat",
            json={
                "message": "Quand semer le mil?",
                "latitude": 14.6925,
                "longitude": -17.4467,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert len(data["response"]) > 0

    def test_chat_retourne_weather(self, client, mock_weather_api, mock_ollama):
        response = client.post(
            "/chat",
            json={
                "message": "Météo aujourd'hui?",
                "latitude": 14.6925,
                "longitude": -17.4467,
            },
        )
        assert response.status_code == 200
        assert "weather" in response.json()

    def test_chat_coords_par_defaut(self, client, mock_weather_api, mock_ollama):
        # Sans latitude/longitude => utilise Dakar par défaut
        response = client.post("/chat", json={"message": "Bonjour"})
        assert response.status_code == 200

    def test_chat_message_vide(self, client, mock_weather_api, mock_ollama):
        response = client.post(
            "/chat",
            json={"message": "", "latitude": 14.6925, "longitude": -17.4467},
        )
        # Le serveur peut répondre 200 ou 422 selon validation
        assert response.status_code in [200, 422]

    def test_chat_body_invalide(self, client):
        response = client.post("/chat", json={})
        # Message requis
        assert response.status_code == 422


class TestRecommend:
    def test_recommend_dakar(self, client, mock_weather_api):
        response = client.get("/recommend/dakar")
        assert response.status_code == 200
        data = response.json()
        assert "city" in data
        assert "recommendations" in data
        assert "advice" in data
        assert isinstance(data["recommendations"], list)
        assert isinstance(data["advice"], list)

    def test_recommend_ville_inconnue(self, client):
        response = client.get("/recommend/paris")
        assert response.status_code in [404, 500]

    def test_recommend_structure_culture(self, client, mock_weather_api):
        response = client.get("/recommend/dakar")
        data = response.json()
        for rec in data["recommendations"]:
            assert "culture" in rec
            assert "reason" in rec
            assert "advice" in rec
