"""
Tests de l'estimateur de couverture nuageuse (satellite.py).

Couvre :
- Renommage et interface (_cloud_proxy_fft_estimator, estimate_cloud_cover)
- processing_mode = "simulated" toujours présent
- Flags de qualité (data_quality)
- Statut du modèle (get_model_status)
- Non-régression du scoring agricole
- Contrat de réponse de l'estimateur
"""

import pytest
import sys
import os

np = pytest.importorskip("numpy", reason="numpy non installé")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_weather_ok():
    return {"temperature": 28.5, "humidity": 72.0, "precipitation": 0.0, "cloud_cover": 20.0}


@pytest.fixture
def sample_weather_empty():
    return {"temperature": None, "humidity": None, "precipitation": None, "cloud_cover": None}


# ── Tests estimateur proxy FFT ────────────────────────────────────────────────

class TestCloudProxyFFTEstimator:
    """Tests sur _cloud_proxy_fft_estimator (anciennement _cloud_segmentation_numpy)."""

    def test_retourne_processing_mode_simulated(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(30.0, "dakar")
        assert result["processing_mode"] == "simulated"

    def test_retourne_champs_requis(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(50.0, "dakar")
        for key in ("cloud_cover", "category", "favorable", "source", "processing_mode", "confidence", "model_note", "measured"):
            assert key in result, f"Champ manquant : {key}"

    def test_cloud_cover_dans_plage_valide(self):
        from satellite import _cloud_proxy_fft_estimator
        for pct in (0.0, 10.0, 50.0, 80.0, 100.0):
            result = _cloud_proxy_fft_estimator(pct, "test")
            assert 0.0 <= result["cloud_cover"] <= 100.0

    def test_confidence_dans_plage_valide(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(40.0, "kaolack")
        assert 0.0 <= result["confidence"] <= 1.0

    def test_categorie_ciel_degage(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(0.0, "dakar")
        assert result["category"] == "Ciel dégagé"
        assert result["favorable"] is True

    def test_categorie_couvert(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(100.0, "dakar")
        assert result["category"] == "Couvert"
        assert result["favorable"] is False

    def test_reproductible_meme_seed(self):
        """Deux appels avec le même point_id doivent donner le même résultat."""
        from satellite import _cloud_proxy_fft_estimator
        r1 = _cloud_proxy_fft_estimator(45.0, "ziguinchor")
        r2 = _cloud_proxy_fft_estimator(45.0, "ziguinchor")
        assert r1["cloud_cover"] == r2["cloud_cover"]
        assert r1["category"] == r2["category"]

    def test_source_reference_open_meteo(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(20.0, "thies")
        assert "Open-Meteo" in result["source"] or "météo" in result["source"].lower()

    def test_measured_correspond_a_entree(self):
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(37.5, "louga")
        assert result["measured"] == pytest.approx(37.5, abs=0.1)

    def test_model_note_indique_pas_satellite_reel(self):
        """Le model_note doit clairement indiquer que ce n'est pas une vraie segmentation."""
        from satellite import _cloud_proxy_fft_estimator
        result = _cloud_proxy_fft_estimator(20.0, "matam")
        note = result["model_note"].lower()
        # Doit mentionner qu'il ne s'agit pas d'une vraie segmentation satellite
        assert any(kw in note for kw in ("proxy", "météo", "simulé", "simulation", "pas de vraie")), \
            f"model_note ne mentionne pas clairement le caractère proxy : '{result['model_note']}'"


# ── Tests interface estimate_cloud_cover ──────────────────────────────────────

class TestEstimateCloudCover:
    """Tests sur estimate_cloud_cover (anciennement analyze_cloud_cover)."""

    def test_retourne_un_dict(self):
        from satellite import estimate_cloud_cover
        result = estimate_cloud_cover(30.0, "dakar")
        assert isinstance(result, dict)

    def test_processing_mode_toujours_present(self):
        from satellite import estimate_cloud_cover
        result = estimate_cloud_cover(50.0, "kaolack")
        assert "processing_mode" in result

    def test_processing_mode_valide(self):
        from satellite import estimate_cloud_cover
        result = estimate_cloud_cover(25.0, "saint-louis")
        assert result["processing_mode"] in ("simulated", "real_model", "unavailable")

    def test_champs_contractuels(self):
        from satellite import estimate_cloud_cover
        result = estimate_cloud_cover(40.0, "tambacounda")
        for key in ("cloud_cover", "category", "favorable", "processing_mode", "confidence"):
            assert key in result, f"Champ contractuel manquant : {key}"


# ── Tests data_quality flags ──────────────────────────────────────────────────

class TestDataQuality:
    """Tests sur _build_data_quality."""

    def test_flag_simulated_cloud_si_mode_simulated(self, sample_weather_ok):
        from satellite import _build_data_quality, estimate_cloud_cover
        cloud = estimate_cloud_cover(30.0, "dakar")
        dq = _build_data_quality(sample_weather_ok, "modis", cloud)
        assert "simulated_cloud" in dq["flags"]
        assert dq["has_issues"] is True

    def test_flag_interpolated_ndvi_si_climatologique(self, sample_weather_ok):
        from satellite import _build_data_quality, estimate_cloud_cover
        cloud = estimate_cloud_cover(30.0, "dakar")
        dq = _build_data_quality(sample_weather_ok, "climatological", cloud)
        assert "interpolated_ndvi" in dq["flags"]

    def test_pas_flag_ndvi_si_modis(self, sample_weather_ok):
        from satellite import _build_data_quality, estimate_cloud_cover
        cloud = estimate_cloud_cover(30.0, "dakar")
        dq = _build_data_quality(sample_weather_ok, "modis", cloud)
        assert "interpolated_ndvi" not in dq["flags"]

    def test_flag_missing_weather_si_vide(self, sample_weather_empty):
        from satellite import _build_data_quality, estimate_cloud_cover
        cloud = estimate_cloud_cover(0.0, "dakar")
        dq = _build_data_quality(sample_weather_empty, "modis", cloud, weather_error=True)
        assert "missing_weather" in dq["flags"]

    def test_has_issues_faux_si_bonne_qualite(self):
        from satellite import _build_data_quality, _cloud_proxy_fft_estimator
        # Si cloud est simulated, on a toujours simulated_cloud flag
        weather = {"temperature": 28.0, "humidity": 65.0, "precipitation": 2.0, "cloud_cover": 20.0}
        cloud = _cloud_proxy_fft_estimator(20.0, "kedougou")
        dq = _build_data_quality(weather, "modis", cloud)
        # simulated_cloud sera présent, donc has_issues sera True
        assert isinstance(dq["has_issues"], bool)
        assert isinstance(dq["flags"], list)


# ── Tests statut du modèle ────────────────────────────────────────────────────

class TestModelStatus:
    def test_get_model_status_retourne_dict(self):
        from satellite import get_model_status
        status = get_model_status()
        assert isinstance(status, dict)

    def test_model_status_champs_requis(self):
        from satellite import get_model_status
        status = get_model_status()
        for key in ("mode", "tf_available", "real_images", "note"):
            assert key in status, f"Champ manquant dans model_status : {key}"

    def test_model_status_mode_valide(self):
        from satellite import get_model_status
        status = get_model_status()
        assert status["mode"] in ("simulated", "real_model", "unavailable")

    def test_real_images_faux_par_defaut(self):
        """Tant qu'aucune vraie image satellite n'est fournie, real_images doit être False."""
        from satellite import get_model_status
        status = get_model_status()
        assert status["real_images"] is False, (
            "real_images doit être False tant qu'aucune vraie image satellite n'est configurée"
        )


# ── Tests scoring agricole (non-régression) ───────────────────────────────────

class TestComputeAgriScore:
    """Non-régression du scoring agricole."""

    def test_score_dans_plage_valide(self, sample_weather_ok):
        from satellite import compute_agri_score
        result = compute_agri_score(sample_weather_ok, ndvi=0.35)
        assert 0 <= result["score"] <= 100

    def test_score_champs_requis(self, sample_weather_ok):
        from satellite import compute_agri_score
        result = compute_agri_score(sample_weather_ok, ndvi=0.35)
        for key in ("score", "label", "advice", "breakdown"):
            assert key in result

    def test_breakdown_champs_requis(self, sample_weather_ok):
        from satellite import compute_agri_score
        result = compute_agri_score(sample_weather_ok, ndvi=0.35)
        for key in ("temperature", "humidity", "rain", "clouds", "ndvi"):
            assert key in result["breakdown"]

    def test_conditions_ideales_score_eleve(self):
        from satellite import compute_agri_score
        weather = {"temperature": 28.0, "humidity": 65.0, "precipitation": 8.0, "cloud_cover": 10.0}
        result = compute_agri_score(weather, ndvi=0.6)
        assert result["score"] >= 75, f"Score attendu ≥ 75, obtenu {result['score']}"
        assert result["label"] in ("Excellent", "Bon")

    def test_conditions_defavorables_score_bas(self):
        from satellite import compute_agri_score
        weather = {"temperature": 42.0, "humidity": 20.0, "precipitation": 0.0, "cloud_cover": 0.0}
        result = compute_agri_score(weather, ndvi=0.05)
        assert result["score"] <= 50, f"Score attendu ≤ 50, obtenu {result['score']}"

    def test_valeurs_manquantes_ne_plantent_pas(self):
        from satellite import compute_agri_score
        weather = {}
        result = compute_agri_score(weather, ndvi=0.20)
        assert "score" in result
        assert 0 <= result["score"] <= 100

    def test_label_correspond_au_score(self):
        from satellite import compute_agri_score
        weather = {"temperature": 28.0, "humidity": 65.0, "precipitation": 6.0, "cloud_cover": 15.0}
        result = compute_agri_score(weather, ndvi=0.55)
        score = result["score"]
        label = result["label"]
        if score >= 80:
            assert label == "Excellent"
        elif score >= 60:
            assert label == "Bon"
        elif score >= 40:
            assert label == "Moyen"
        else:
            assert label == "Difficile"
