"""
AgriAI - Acquisition d'images satellite Sentinel-2
===================================================
Infrastructure pour télécharger des images Sentinel-2 L2A
depuis le Copernicus Data Space Ecosystem (CDSE).

Pour activer le mode "real_model" :
1. Créer un compte GRATUIT sur https://dataspace.copernicus.eu/
2. Définir les variables d'environnement :
       COPERNICUS_USER=votre_email
       COPERNICUS_PASSWORD=votre_mot_de_passe
   Optionnel :
       IMAGE_CACHE_DIR=/tmp/agri_images  (défaut: DATA_DIR/agri_images)
3. Redémarrer le backend — les images seront téléchargées automatiquement.

Sans credentials → retourne None → système en mode "simulated" (estimateur proxy FFT).

Pipeline d'acquisition :
  1. Authentification OAuth2 (Copernicus Identity Service)
  2. Recherche STAC/OData d'un produit S2L2A récent (≤ 30 jours, nuages ≤ 50 %)
  3. Téléchargement du quicklook (preview JPEG 343 × 343 px, auth requise)
  4. Redimensionnement à 256 × 256, normalisation [0, 1]
  5. Cache local numpy (.npy, TTL 24 h)

Format de sortie : np.ndarray (256, 256, 3) float32 [0, 1]
Compatible avec CloudPredictor.predict_from_array() dans models/unet.py.
"""

import hashlib
import io
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import requests

logger = logging.getLogger("image_fetcher")

# ── Endpoints Copernicus Data Space ──────────────────────────────────────────
_CDSE_TOKEN_URL  = (
    "https://identity.dataspace.copernicus.eu"
    "/auth/realms/CDSE/protocol/openid-connect/token"
)
_CDSE_CATALOG    = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
_CDSE_QUICKLOOK  = (
    "https://catalogue.dataspace.copernicus.eu"
    "/odata/v1/Products('{product_id}')/quicklook"
)

_IMAGE_CACHE_TTL = 86400   # 24 h
_TARGET_SIZE     = (256, 256)


class SentinelImageFetcher:
    """
    Récupère des images Sentinel-2 L2A depuis le Copernicus Data Space.

    Exemple d'utilisation :
        fetcher = SentinelImageFetcher()
        if fetcher.is_configured():
            img = fetcher.fetch_for_point(14.6925, -17.4467)
            if img is not None:
                # img est un ndarray (256, 256, 3) float32 [0, 1]
                predictor = CloudPredictor()
                result = predictor.predict_from_array(img)
    """

    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir     = cache_dir or os.path.join(
            os.getenv("IMAGE_CACHE_DIR", os.path.join(os.getenv("DATA_DIR", "/tmp"), "agri_images"))
        )
        self._token: Optional[str] = None
        self._token_expiry: float  = 0.0

    # ── Configuration ─────────────────────────────────────────────────────────

    def is_configured(self) -> bool:
        """Vérifie si les credentials Copernicus sont présents dans l'environnement."""
        return bool(os.getenv("COPERNICUS_USER") and os.getenv("COPERNICUS_PASSWORD"))

    def status(self) -> dict:
        """Retourne le statut de configuration du fetcher (pour /models/status)."""
        configured = self.is_configured()
        return {
            "configured": configured,
            "cache_dir":  self.cache_dir,
            "note": (
                "Credentials Copernicus configurés — téléchargement Sentinel-2 L2A actif."
                if configured else
                "Non configuré. Définir COPERNICUS_USER + COPERNICUS_PASSWORD "
                "pour activer la vraie segmentation satellite (mode real_model)."
            ),
            "how_to_configure": {
                "step_1": "Créer un compte gratuit sur https://dataspace.copernicus.eu/",
                "step_2": "Définir COPERNICUS_USER=email et COPERNICUS_PASSWORD=mdp",
                "step_3": "Redémarrer le backend (ou POST /senegal/reload)",
            },
        }

    # ── Authentification ──────────────────────────────────────────────────────

    def _get_token(self) -> Optional[str]:
        """
        Obtient/renouvelle un token OAuth2 depuis le Copernicus Identity Service.
        Met en cache le token pour éviter les requêtes répétées (durée ~600 s).
        """
        if self._token and time.time() < self._token_expiry:
            return self._token

        user = os.getenv("COPERNICUS_USER", "")
        pwd  = os.getenv("COPERNICUS_PASSWORD", "")
        if not user or not pwd:
            return None

        try:
            resp = requests.post(
                _CDSE_TOKEN_URL,
                data={
                    "grant_type": "password",
                    "client_id":  "cdse-public",
                    "username":   user,
                    "password":   pwd,
                },
                timeout=15,
            )
            if resp.status_code == 200:
                data               = resp.json()
                self._token        = data.get("access_token")
                expires_in         = data.get("expires_in", 600)
                self._token_expiry = time.time() + expires_in - 60   # 60 s de marge
                logger.info("Token Copernicus obtenu (expire dans %d s)", expires_in)
                return self._token
            else:
                logger.warning(
                    "Échec auth Copernicus HTTP %d — vérifier COPERNICUS_USER/PASSWORD",
                    resp.status_code,
                )
        except Exception as e:
            logger.warning("Erreur auth Copernicus: %s", e)

        return None

    # ── Recherche de produits STAC/OData ─────────────────────────────────────

    def _search_recent_product(
        self,
        lat: float,
        lon: float,
        max_cloud_pct: float = 50.0,
        days_back: int = 30,
    ) -> Optional[str]:
        """
        Cherche un produit Sentinel-2 L2A récent pour un point géographique.

        Args:
            lat, lon       : coordonnées du point
            max_cloud_pct  : couverture nuageuse maximale tolérée (%)
            days_back      : fenêtre temporelle de recherche (jours depuis aujourd'hui)

        Returns:
            product_id (str UUID) ou None si aucun produit disponible
        """
        start_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
        # Bounding box 0.5° autour du point
        bbox_wkt = (
            f"POLYGON(("
            f"{lon - 0.25:.4f} {lat - 0.25:.4f},"
            f"{lon + 0.25:.4f} {lat - 0.25:.4f},"
            f"{lon + 0.25:.4f} {lat + 0.25:.4f},"
            f"{lon - 0.25:.4f} {lat + 0.25:.4f},"
            f"{lon - 0.25:.4f} {lat - 0.25:.4f}"
            f"))"
        )
        odata_filter = (
            f"OData.CSC.Intersects(area=geography'SRID=4326;{bbox_wkt}')"
            f" and Collection/Name eq 'SENTINEL-2'"
            f" and Attributes/OData.CSC.StringAttribute/any("
            f"att:att/Name eq 'productType'"
            f" and att/OData.CSC.StringAttribute/Value eq 'S2MSI2A')"
            f" and ContentDate/Start gt {start_date}T00:00:00.000Z"
            f" and Attributes/OData.CSC.DoubleAttribute/any("
            f"att:att/Name eq 'cloudCover'"
            f" and att/OData.CSC.DoubleAttribute/Value lt {max_cloud_pct:.1f})"
        )
        try:
            resp = requests.get(
                _CDSE_CATALOG,
                params={
                    "$filter":  odata_filter,
                    "$orderby": "ContentDate/Start desc",
                    "$top":     1,
                    "$expand":  "Attributes",
                },
                timeout=15,
            )
            if resp.status_code == 200:
                items = resp.json().get("value", [])
                if items:
                    pid  = items[0].get("Id")
                    name = items[0].get("Name", "")[:40]
                    logger.info(
                        "Produit S2L2A trouvé pour (%.4f, %.4f): %s", lat, lon, name
                    )
                    return pid
                else:
                    logger.debug(
                        "Aucun produit S2L2A dans les %d jours pour (%.4f, %.4f)",
                        days_back, lat, lon,
                    )
            else:
                logger.warning("Catalogue Copernicus HTTP %d", resp.status_code)
        except Exception as e:
            logger.warning(
                "Erreur recherche Copernicus pour (%.4f, %.4f): %s", lat, lon, e
            )

        return None

    # ── Téléchargement du quicklook ───────────────────────────────────────────

    def _download_quicklook(
        self, product_id: str, token: str
    ) -> Optional[np.ndarray]:
        """
        Télécharge le quicklook (aperçu JPEG ~343 px) d'un produit Sentinel-2.
        Nécessite un token OAuth2 valide.

        Le quicklook est une image RGB basse résolution suffisante pour l'analyse
        de couverture nuageuse par le modèle U-Net.

        Returns:
            ndarray (256, 256, 3) float32 [0, 1] ou None si échec
        """
        url = _CDSE_QUICKLOOK.format(product_id=product_id)
        try:
            resp = requests.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=30,
                stream=True,
            )
            if resp.status_code == 200:
                arr = self._jpeg_bytes_to_array(resp.content)
                if arr is not None:
                    logger.info(
                        "Quicklook S2 téléchargé: product_id=%s... shape=%s",
                        product_id[:12], arr.shape,
                    )
                return arr
            else:
                logger.warning(
                    "Quicklook HTTP %d pour product_id=%s", resp.status_code, product_id[:12]
                )
        except Exception as e:
            logger.warning("Erreur téléchargement quicklook %s: %s", product_id[:12], e)

        return None

    def _jpeg_bytes_to_array(self, jpeg_bytes: bytes) -> Optional[np.ndarray]:
        """
        Convertit des bytes JPEG en ndarray float32 [0, 1] redimensionné à (256, 256, 3).
        Nécessite Pillow (optionnel, listé dans requirements_dev.txt).
        """
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")
            img = img.resize(_TARGET_SIZE, Image.LANCZOS)
            return np.array(img, dtype=np.float32) / 255.0
        except ImportError:
            logger.warning(
                "Pillow non installé — décodage quicklook impossible. "
                "Installer avec: pip install Pillow"
            )
            return None
        except Exception as e:
            logger.warning("Erreur décodage JPEG quicklook: %s", e)
            return None

    # ── Cache local d'images ──────────────────────────────────────────────────

    def _cache_path(self, lat: float, lon: float) -> str:
        key  = f"{lat:.4f}_{lon:.4f}"
        h    = hashlib.md5(key.encode()).hexdigest()[:8]
        date = datetime.utcnow().strftime("%Y%m%d")
        return os.path.join(self.cache_dir, f"s2_{h}_{date}.npy")

    def _load_from_cache(self, lat: float, lon: float) -> Optional[np.ndarray]:
        path = self._cache_path(lat, lon)
        if not os.path.exists(path):
            return None
        age = time.time() - os.path.getmtime(path)
        if age > _IMAGE_CACHE_TTL:
            logger.debug("Cache image expiré pour (%.4f, %.4f) — téléchargement", lat, lon)
            return None
        try:
            arr = np.load(path)
            logger.debug("Image S2 depuis cache: %s (age=%.0f s)", path, age)
            return arr
        except Exception as e:
            logger.warning("Erreur lecture cache image %s: %s", path, e)
            return None

    def _save_to_cache(self, lat: float, lon: float, img: np.ndarray):
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            path = self._cache_path(lat, lon)
            np.save(path, img)
            logger.debug("Image S2 mise en cache: %s", path)
        except Exception as e:
            logger.warning("Erreur écriture cache image: %s", e)

    # ── Point d'entrée principal ──────────────────────────────────────────────

    def fetch_for_point(
        self,
        lat: float,
        lon: float,
        max_cloud_pct: float = 50.0,
    ) -> Optional[np.ndarray]:
        """
        Retourne une image Sentinel-2 pour ce point, ou None si indisponible.

        Ordre de résolution :
          1. Cache local (TTL 24 h)
          2. Auth Copernicus
          3. Recherche STAC/OData
          4. Téléchargement quicklook
          5. Mise en cache + retour

        Returns:
            np.ndarray (256, 256, 3) float32 [0, 1] si image disponible, sinon None.
            None → le système utilisera l'estimateur proxy FFT (processing_mode="simulated").
        """
        if not self.is_configured():
            return None

        # 1. Cache local
        cached = self._load_from_cache(lat, lon)
        if cached is not None:
            return cached

        # 2. Auth
        token = self._get_token()
        if token is None:
            logger.warning(
                "Auth Copernicus impossible pour (%.4f, %.4f) — mode simulated", lat, lon
            )
            return None

        # 3. Recherche
        product_id = self._search_recent_product(lat, lon, max_cloud_pct=max_cloud_pct)
        if product_id is None:
            logger.info(
                "Pas de produit S2 disponible pour (%.4f, %.4f) — mode simulated", lat, lon
            )
            return None

        # 4. Download
        img = self._download_quicklook(product_id, token)
        if img is None:
            return None

        # 5. Cache
        self._save_to_cache(lat, lon, img)
        logger.info(
            "Image Sentinel-2 L2A téléchargée pour (%.4f, %.4f) — mode real_model activé",
            lat, lon,
        )
        return img
