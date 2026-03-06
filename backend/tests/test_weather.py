"""
Tests de la collecte météo (data/collect_weather.py).
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "data"))


class TestWeatherCollection:
    def test_collect_weather_success(self):
        from collect_weather import collect_weather

        mock_data = {
            "current": {"temperature_2m": 28.5},
            "hourly": {},
            "daily": {},
        }
        with patch("requests.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_data
            mock_get.return_value = mock_resp

            result = collect_weather("Dakar", 14.6925, -17.4467)

        assert result["success"] is True
        assert "data" in result
        assert result["data"]["city"] == "Dakar"
        assert "collected_at" in result["data"]

    def test_collect_weather_erreur_reseau(self):
        from collect_weather import collect_weather

        with patch("requests.get", side_effect=Exception("timeout")):
            result = collect_weather("Dakar", 14.6925, -17.4467)

        assert result["success"] is False
        assert "error" in result
        assert result["city"] == "Dakar"

    def test_7_villes_configurees(self):
        from collect_weather import CITIES

        assert len(CITIES) == 7
        assert "Dakar" in CITIES
        assert "Bamako" in CITIES
        assert "Abidjan" in CITIES
        assert "Ouagadougou" in CITIES
        assert "Niamey" in CITIES

    def test_villes_ont_coordonnees(self):
        from collect_weather import CITIES

        for city, coords in CITIES.items():
            assert "lat" in coords, f"{city} doit avoir une latitude"
            assert "lon" in coords, f"{city} doit avoir une longitude"
            assert -90 <= coords["lat"] <= 90
            assert -180 <= coords["lon"] <= 180

    def test_weather_code_significations(self):
        from collect_weather import get_weather_code_meaning

        assert get_weather_code_meaning(0) == "Ciel dégagé"
        assert get_weather_code_meaning(95) == "Orage"
        assert get_weather_code_meaning(999) == "Inconnu"

    def test_save_to_file(self, tmp_path):
        from collect_weather import save_to_file

        data = {"city": "Dakar", "temperature": 28.5}
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            filepath = save_to_file(data, "test_weather")
            assert os.path.exists(filepath)

            with open(filepath) as f:
                content = f.read()
            assert "Dakar" in content
        finally:
            os.chdir(original_cwd)


class TestWeatherCodeMeanings:
    """Tests des codes météo WMO"""

    @pytest.mark.parametrize(
        "code, expected",
        [
            (0, "Ciel dégagé"),
            (2, "Partiellement nuageux"),
            (3, "Couvert"),
            (61, "Pluie légère"),
            (63, "Pluie modérée"),
            (65, "Forte pluie"),
            (80, "Averses légères"),
            (95, "Orage"),
        ],
    )
    def test_codes_meteo(self, code, expected):
        from collect_weather import get_weather_code_meaning
        assert get_weather_code_meaning(code) == expected
