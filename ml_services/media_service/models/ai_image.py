"""AI-generated image detector using ViT classification, frequency analysis, and EXIF metadata."""

from __future__ import annotations

import io
import logging
from typing import Any

import numpy as np

from config import Config

logger = logging.getLogger(__name__)


class AIImageDetector:
    """Detect AI-generated images via an ensemble of three signals.

    Components
    ----------
    1. **ViT-Large classifier** - Vision Transformer fine-tuned on real vs. AI-generated images.
    2. **Frequency analysis** - DCT and FFT spectral fingerprinting (AI images often lack
       high-frequency noise patterns present in camera sensor data).
    3. **EXIF metadata heuristic** - Real photographs usually carry camera/lens EXIF tags;
       AI-generated images typically have none or synthetic metadata.

    The final score is a weighted ensemble of the three.
    """

    # Ensemble weights
    W_VIT = 0.55
    W_FREQ = 0.30
    W_EXIF = 0.15

    def __init__(self, model_name: str | None = None, device: str | None = None) -> None:
        self.model_name = model_name or Config.AI_IMAGE_MODEL
        self.device = device or Config.resolve_device()
        self.model: Any | None = None
        self.processor: Any | None = None
        self._loaded = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self) -> None:
        try:
            self._load_model()
            self._loaded = True
            self._load_error: str | None = None
            logger.info("AIImageDetector loaded on %s", self.device)
        except Exception as exc:
            self._load_error = str(exc)
            logger.warning(
                "AIImageDetector load failed (%s). Running in fallback mode "
                "(frequency + EXIF analysis only).",
                exc,
            )
            self._loaded = False

    def _load_model(self) -> None:
        import torch
        from transformers import ViTForImageClassification, ViTImageProcessor  # type: ignore[import-untyped]

        self.processor = ViTImageProcessor.from_pretrained(self.model_name)

        # Load ViT and replace head for binary classification
        self.model = ViTForImageClassification.from_pretrained(
            self.model_name,
            num_labels=2,
            ignore_mismatched_sizes=True,
        )
        device = torch.device(self.device)
        self.model = self.model.to(device)
        self.model.eval()

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(self, image_bytes: bytes) -> dict:
        """Analyse an image and return AI-generation detection results."""
        try:
            from PIL import Image  # type: ignore[import-untyped]

            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except Exception as exc:
            logger.error("Failed to open image: %s", exc)
            return self._fallback_result(error="Could not open image")

        # --- Component scores ---
        vit_error: str | None = None
        if self._loaded:
            vit_score = self._vit_score(image)
        else:
            vit_score = 0.5
            vit_error = "ViT model not loaded; using neutral fallback"
            logger.warning(vit_error)

        freq_score = self._frequency_score(image)
        exif_score = self._exif_score(image_bytes)

        # Weighted ensemble
        confidence = (
            self.W_VIT * vit_score
            + self.W_FREQ * freq_score
            + self.W_EXIF * exif_score
        )
        confidence = float(np.clip(confidence, 0.0, 1.0))

        details: dict[str, Any] = {
            "vit_score": round(vit_score, 4),
            "frequency_score": round(freq_score, 4),
            "exif_score": round(exif_score, 4),
            "model_loaded": self._loaded,
        }
        if vit_error:
            details["vit_error"] = vit_error

        return {
            "is_ai_generated": confidence >= Config.AI_IMAGE_THRESHOLD,
            "confidence": round(confidence, 4),
            "details": details,
        }

    # ------------------------------------------------------------------
    # ViT classification
    # ------------------------------------------------------------------

    def _vit_score(self, image: Any) -> float:
        """Classify the image with the ViT model. Returns P(AI-generated)."""
        try:
            import torch

            inputs = self.processor(images=image, return_tensors="pt")
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                logits = self.model(**inputs).logits
                probs = torch.softmax(logits, dim=1)

            # Index 1 = AI-generated class
            return float(probs[0, 1].item())
        except Exception as exc:
            logger.warning(
                "ViT inference failed: %s. Returning neutral 0.5 — result may be unreliable.", exc
            )
            return 0.5  # neutral fallback — logged above

    # ------------------------------------------------------------------
    # Frequency (DCT / FFT) analysis
    # ------------------------------------------------------------------

    def _frequency_score(self, image: Any) -> float:
        """Analyse the frequency spectrum for AI-generation artifacts.

        Real camera images have characteristic high-frequency noise from the
        sensor.  AI-generated images often show smoother spectra or periodic
        artefacts from the generation grid.
        """
        try:
            import cv2  # type: ignore[import-untyped]

            img_array = np.array(image)
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY).astype(np.float32)

            # --- FFT analysis ---
            f_transform = np.fft.fft2(gray)
            f_shift = np.fft.fftshift(f_transform)
            magnitude = np.log1p(np.abs(f_shift))

            h, w = magnitude.shape
            cy, cx = h // 2, w // 2

            # Ratio of high-frequency to low-frequency energy
            radius = min(h, w) // 4
            low_freq = magnitude[cy - radius:cy + radius, cx - radius:cx + radius]
            high_freq_energy = magnitude.sum() - low_freq.sum()
            total_energy = magnitude.sum() + 1e-10
            hf_ratio = high_freq_energy / total_energy

            # --- DCT analysis ---
            dct = cv2.dct(gray)
            dct_abs = np.abs(dct)

            # Smoothness metric: ratio of near-zero DCT coefficients
            near_zero = float(np.sum(dct_abs < 1.0)) / (dct_abs.size + 1e-10)

            # Combine: AI images tend to have lower HF ratio and higher near-zero ratio
            score = 0.0
            if hf_ratio < 0.75:
                score += 0.5
            if near_zero > 0.5:
                score += 0.3
            # Check for periodic artefacts in the FFT
            if self._has_periodic_artifacts(magnitude):
                score += 0.2

            return float(np.clip(score, 0.0, 1.0))
        except Exception as exc:
            logger.error("Frequency analysis failed: %s", exc)
            return 0.5

    @staticmethod
    def _has_periodic_artifacts(magnitude: np.ndarray) -> bool:
        """Check for suspicious periodic peaks in the FFT magnitude spectrum."""
        try:
            h, w = magnitude.shape
            cy, cx = h // 2, w // 2

            # Sample radial slices and check for repeated peaks
            horizontal = magnitude[cy, cx:]
            if len(horizontal) < 10:
                return False

            # Simple peak-counting heuristic
            diff = np.diff(horizontal)
            sign_changes = np.sum(np.diff(np.sign(diff)) != 0)
            # Many sign changes relative to length suggest periodic artifacts
            return sign_changes > len(horizontal) * 0.4
        except Exception:
            return False

    # ------------------------------------------------------------------
    # EXIF metadata heuristic
    # ------------------------------------------------------------------

    def _exif_score(self, image_bytes: bytes) -> float:
        """Score based on EXIF metadata presence.

        Real photographs usually contain camera model, lens, exposure, GPS, etc.
        AI-generated images typically have no EXIF or only software tags.
        """
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS  # type: ignore[import-untyped]

            image = Image.open(io.BytesIO(image_bytes))
            exif_data = image.getexif()

            if not exif_data:
                # No EXIF at all -> likely AI
                return 0.8

            tag_names = set()
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, str(tag_id))
                tag_names.add(tag_name)

            # Camera-related tags that indicate a real photo
            camera_tags = {"Make", "Model", "ExposureTime", "FNumber", "ISOSpeedRatings",
                           "FocalLength", "LensModel", "LensMake", "DateTimeOriginal"}
            found = camera_tags & tag_names
            camera_score = len(found) / len(camera_tags)

            # More camera tags found -> less likely AI
            return float(np.clip(1.0 - camera_score, 0.0, 1.0))
        except Exception as exc:
            logger.error("EXIF analysis failed: %s", exc)
            return 0.5

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback_result(error: str | None = None) -> dict:
        details: dict[str, Any] = {"fallback": True}
        if error:
            details["error"] = error
        return {
            "is_ai_generated": False,
            "confidence": 0.0,
            "details": details,
        }

    @property
    def is_loaded(self) -> bool:
        return self._loaded
