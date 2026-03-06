"""
AgriAI - Modèle U-Net pour analyse de couverture nuageuse
Segmentation d'images satellites Sentinel-2
"""

import numpy as np
from typing import Optional, Tuple
import os


def build_unet(input_shape: Tuple[int, int, int] = (256, 256, 3)) -> "tf.keras.Model":
    """
    Construit le modèle U-Net pour segmentation de nuages.

    Architecture:
        Encoder: 4 blocs Conv + MaxPooling
        Bottleneck: 2 couches Conv
        Decoder: 4 blocs Conv + UpSampling + Skip connections
        Output: Sigmoid (masque binaire nuage/non-nuage)

    Args:
        input_shape: Dimensions de l'image d'entrée (H, W, C)

    Returns:
        Modèle Keras compilé
    """
    try:
        import tensorflow as tf
        from tensorflow.keras import layers, Model
    except ImportError:
        raise ImportError(
            "TensorFlow requis: pip install tensorflow\n"
            "Ou: pip install tensorflow-cpu (plus léger)"
        )

    inputs = layers.Input(input_shape, name="input_image")

    # ── Encoder ──────────────────────────────────────────────────────────────
    # Bloc 1
    c1 = _conv_block(inputs, 64, name="enc1")
    p1 = layers.MaxPooling2D(2, name="pool1")(c1)

    # Bloc 2
    c2 = _conv_block(p1, 128, name="enc2")
    p2 = layers.MaxPooling2D(2, name="pool2")(c2)

    # Bloc 3
    c3 = _conv_block(p2, 256, name="enc3")
    p3 = layers.MaxPooling2D(2, name="pool3")(c3)

    # Bloc 4
    c4 = _conv_block(p3, 512, name="enc4")
    p4 = layers.MaxPooling2D(2, name="pool4")(c4)

    # ── Bottleneck ────────────────────────────────────────────────────────────
    bottleneck = _conv_block(p4, 1024, name="bottleneck")

    # ── Decoder ──────────────────────────────────────────────────────────────
    # Bloc 4 (up)
    u4 = layers.Conv2DTranspose(512, 2, strides=2, padding="same", name="up4")(bottleneck)
    u4 = layers.concatenate([u4, c4], name="skip4")
    d4 = _conv_block(u4, 512, name="dec4")

    # Bloc 3 (up)
    u3 = layers.Conv2DTranspose(256, 2, strides=2, padding="same", name="up3")(d4)
    u3 = layers.concatenate([u3, c3], name="skip3")
    d3 = _conv_block(u3, 256, name="dec3")

    # Bloc 2 (up)
    u2 = layers.Conv2DTranspose(128, 2, strides=2, padding="same", name="up2")(d3)
    u2 = layers.concatenate([u2, c2], name="skip2")
    d2 = _conv_block(u2, 128, name="dec2")

    # Bloc 1 (up)
    u1 = layers.Conv2DTranspose(64, 2, strides=2, padding="same", name="up1")(d2)
    u1 = layers.concatenate([u1, c1], name="skip1")
    d1 = _conv_block(u1, 64, name="dec1")

    # ── Output ────────────────────────────────────────────────────────────────
    outputs = layers.Conv2D(1, 1, activation="sigmoid", name="output_mask")(d1)

    model = tf.keras.Model(inputs, outputs, name="AgriAI_UNet")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
        loss="binary_crossentropy",
        metrics=["accuracy", _iou_metric],
    )
    return model


def _conv_block(x, filters: int, name: str):
    """Double couche Conv2D + BatchNorm + ReLU"""
    try:
        from tensorflow.keras import layers
    except ImportError:
        raise ImportError("TensorFlow requis")

    x = layers.Conv2D(filters, 3, padding="same", name=f"{name}_conv1")(x)
    x = layers.BatchNormalization(name=f"{name}_bn1")(x)
    x = layers.Activation("relu", name=f"{name}_relu1")(x)

    x = layers.Conv2D(filters, 3, padding="same", name=f"{name}_conv2")(x)
    x = layers.BatchNormalization(name=f"{name}_bn2")(x)
    x = layers.Activation("relu", name=f"{name}_relu2")(x)

    return x


def _iou_metric(y_true, y_pred):
    """Intersection over Union pour évaluation de segmentation"""
    try:
        import tensorflow as tf
    except ImportError:
        raise ImportError("TensorFlow requis")

    y_pred = tf.cast(y_pred > 0.5, tf.float32)
    intersection = tf.reduce_sum(y_true * y_pred)
    union = tf.reduce_sum(y_true) + tf.reduce_sum(y_pred) - intersection
    return (intersection + 1e-7) / (union + 1e-7)


# ── Prédiction ───────────────────────────────────────────────────────────────

class CloudPredictor:
    """
    Prédicteur de couverture nuageuse à partir d'images satellites.

    Usage:
        predictor = CloudPredictor(model_path='models/unet_weights.h5')
        result = predictor.predict_from_array(image_array)
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self._model_path = model_path
        self._input_size = (256, 256)

    def load_model(self, model_path: Optional[str] = None):
        """Charge les poids du modèle entraîné"""
        try:
            import tensorflow as tf
        except ImportError:
            raise ImportError("TensorFlow requis: pip install tensorflow")

        path = model_path or self._model_path
        if path and os.path.exists(path):
            self.model = tf.keras.models.load_model(
                path,
                custom_objects={"_iou_metric": _iou_metric},
            )
        else:
            # Mode démo: modèle non entraîné
            self.model = build_unet()

    def predict_from_array(self, image: np.ndarray) -> dict:
        """
        Prédit la couverture nuageuse depuis un tableau numpy.

        Args:
            image: Array (H, W, 3) normalisé [0, 1]

        Returns:
            dict: cloud_cover (%), mask, category, recommendation
        """
        if self.model is None:
            self.load_model()

        # Redimensionner si nécessaire
        processed = self._preprocess(image)

        # Prédiction
        mask = self.model.predict(processed, verbose=0)[0, :, :, 0]

        cloud_pct = float((mask > 0.5).sum() / mask.size * 100)

        return {
            "cloud_cover": round(cloud_pct, 2),
            "mask": mask.tolist(),
            "category": self._categorize(cloud_pct),
            "recommendation": self._recommend(cloud_pct),
            "favorable": cloud_pct < 30,
        }

    def predict_from_file(self, image_path: str) -> dict:
        """
        Prédit depuis un fichier image.

        Args:
            image_path: Chemin vers l'image satellite

        Returns:
            dict: Résultats de prédiction
        """
        try:
            from PIL import Image
        except ImportError:
            raise ImportError("Pillow requis: pip install Pillow")

        img = Image.open(image_path).convert("RGB")
        img = img.resize(self._input_size)
        arr = np.array(img) / 255.0
        return self.predict_from_array(arr)

    def _preprocess(self, image: np.ndarray) -> np.ndarray:
        """Normalise et redimensionne l'image"""
        try:
            from PIL import Image
        except ImportError:
            # Fallback sans PIL
            if image.shape[:2] != self._input_size:
                raise ValueError(
                    f"Image doit être {self._input_size}. "
                    "Installez Pillow pour le redimensionnement automatique: pip install Pillow"
                )
            arr = image
        else:
            if image.dtype != np.float32 and image.max() > 1.0:
                image = image / 255.0
            pil = Image.fromarray((image * 255).astype(np.uint8))
            pil = pil.resize(self._input_size)
            arr = np.array(pil) / 255.0

        return arr[np.newaxis, ...]  # Ajouter dimension batch

    @staticmethod
    def _categorize(cloud_pct: float) -> str:
        if cloud_pct < 10:
            return "Ciel dégagé"
        elif cloud_pct < 30:
            return "Faiblement nuageux"
        elif cloud_pct < 60:
            return "Partiellement nuageux"
        elif cloud_pct < 80:
            return "Très nuageux"
        else:
            return "Couvert"

    @staticmethod
    def _recommend(cloud_pct: float) -> str:
        if cloud_pct < 30:
            return "Conditions favorables pour les récoltes et activités agricoles"
        elif cloud_pct < 60:
            return "Conditions modérées, surveiller les prévisions"
        else:
            return "Conditions défavorables, reporter les traitements et récoltes"


# ── Entraînement ─────────────────────────────────────────────────────────────

def train_model(
    train_images: np.ndarray,
    train_masks: np.ndarray,
    val_images: Optional[np.ndarray] = None,
    val_masks: Optional[np.ndarray] = None,
    epochs: int = 50,
    batch_size: int = 8,
    save_path: str = "models/unet_weights.h5",
) -> "tf.keras.callbacks.History":
    """
    Entraîne le modèle U-Net.

    Args:
        train_images: (N, 256, 256, 3) normalisé [0, 1]
        train_masks:  (N, 256, 256, 1) binaire [0, 1]
        val_images:   Optionnel, images de validation
        val_masks:    Optionnel, masques de validation
        epochs:       Nombre d'époques
        batch_size:   Taille du batch
        save_path:    Où sauvegarder les poids

    Returns:
        Historique d'entraînement
    """
    try:
        import tensorflow as tf
    except ImportError:
        raise ImportError("TensorFlow requis: pip install tensorflow")

    model = build_unet()
    model.summary()

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            save_path,
            save_best_only=True,
            monitor="val_loss" if val_images is not None else "loss",
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            factor=0.5,
            patience=5,
            min_lr=1e-6,
            verbose=1,
        ),
        tf.keras.callbacks.TensorBoard(log_dir="logs/unet"),
    ]

    validation_data = None
    if val_images is not None and val_masks is not None:
        validation_data = (val_images, val_masks)

    history = model.fit(
        train_images,
        train_masks,
        epochs=epochs,
        batch_size=batch_size,
        validation_data=validation_data,
        callbacks=callbacks,
    )

    return history


# ── Données synthétiques (test/démo) ────────────────────────────────────────

def generate_demo_data(n_samples: int = 10) -> Tuple[np.ndarray, np.ndarray]:
    """
    Génère des données synthétiques pour tester le pipeline.
    NE PAS utiliser pour un vrai entraînement.
    """
    np.random.seed(42)
    images = np.random.rand(n_samples, 256, 256, 3).astype(np.float32)
    masks = (np.random.rand(n_samples, 256, 256, 1) > 0.7).astype(np.float32)
    return images, masks


# ── Script principal ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🛰️  AgriAI - U-Net pour analyse nuageuse")
    print("=" * 50)

    # Test de construction du modèle
    try:
        model = build_unet()
        total_params = model.count_params()
        print(f"✅ Modèle construit: {total_params:,} paramètres")

        # Test avec données synthétiques
        print("\n📊 Test avec données synthétiques...")
        images, masks = generate_demo_data(n_samples=2)
        predictor = CloudPredictor()
        result = predictor.predict_from_array(images[0])
        print(f"✅ Prédiction: {result['cloud_cover']}% de nuages")
        print(f"   Catégorie: {result['category']}")
        print(f"   {result['recommendation']}")

    except ImportError as e:
        print(f"⚠️  {e}")
        print("\nPour utiliser le U-Net:")
        print("  pip install tensorflow Pillow numpy")
