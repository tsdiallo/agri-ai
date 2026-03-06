"""
Tests du modèle U-Net (numpy requis, TensorFlow optionnel).
"""

import pytest
import sys
import os

# Skip tout le module si numpy absent (CI léger)
np = pytest.importorskip("numpy", reason="numpy non installé — pip install numpy")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "models"))


class TestCloudPredictor:
    def test_import_module(self):
        from unet import CloudPredictor, generate_demo_data

        assert CloudPredictor is not None
        assert generate_demo_data is not None

    def test_generate_demo_data_shape(self):
        from unet import generate_demo_data

        images, masks = generate_demo_data(n_samples=3)
        assert images.shape == (3, 256, 256, 3)
        assert masks.shape == (3, 256, 256, 1)

    def test_generate_demo_data_valeurs(self):
        from unet import generate_demo_data

        images, masks = generate_demo_data(n_samples=2)
        assert images.min() >= 0.0
        assert images.max() <= 1.0
        assert set(np.unique(masks)).issubset({0.0, 1.0})

    def test_categorize_ciel_degage(self):
        from unet import CloudPredictor

        assert CloudPredictor._categorize(5.0) == "Ciel dégagé"

    def test_categorize_faiblement_nuageux(self):
        from unet import CloudPredictor

        assert CloudPredictor._categorize(20.0) == "Faiblement nuageux"

    def test_categorize_partiellement_nuageux(self):
        from unet import CloudPredictor

        assert CloudPredictor._categorize(45.0) == "Partiellement nuageux"

    def test_categorize_tres_nuageux(self):
        from unet import CloudPredictor

        assert CloudPredictor._categorize(70.0) == "Très nuageux"

    def test_categorize_couvert(self):
        from unet import CloudPredictor

        assert CloudPredictor._categorize(90.0) == "Couvert"

    def test_recommend_favorable(self):
        from unet import CloudPredictor

        rec = CloudPredictor._recommend(10.0)
        assert "favorables" in rec.lower()

    def test_recommend_moderee(self):
        from unet import CloudPredictor

        rec = CloudPredictor._recommend(45.0)
        assert len(rec) > 0

    def test_recommend_defavorable(self):
        from unet import CloudPredictor

        rec = CloudPredictor._recommend(85.0)
        assert "défavorables" in rec.lower()

    @pytest.mark.skipif(
        os.environ.get("CI") == "true",
        reason="TensorFlow non disponible en CI léger",
    )
    def test_predict_from_array_shape(self):
        """Test complet avec TensorFlow (skip automatique en CI)."""
        try:
            from unet import CloudPredictor

            predictor = CloudPredictor()
            image = np.random.rand(256, 256, 3).astype(np.float32)
            result = predictor.predict_from_array(image)
            assert "cloud_cover" in result
            assert "category" in result
            assert "recommendation" in result
            assert "favorable" in result
            assert 0.0 <= result["cloud_cover"] <= 100.0
        except ImportError:
            pytest.skip("TensorFlow non installé")
