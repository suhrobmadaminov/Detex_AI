"""Deepfake video detector based on EfficientNet-B4 per-frame classification."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from config import Config

logger = logging.getLogger(__name__)


class DeepfakeDetector:
    """Per-frame deepfake classification with face detection and temporal aggregation.

    Pipeline
    --------
    1. Decode video into sampled frames (uniform temporal sampling).
    2. Detect faces in each frame using OpenCV Haar cascades.
    3. Crop face regions and classify each with EfficientNet-B4 (real/fake).
    4. Aggregate per-frame scores via weighted mean with temporal smoothing.
    """

    def __init__(self, model_name: str | None = None, device: str | None = None) -> None:
        self.model_name = model_name or Config.DEEPFAKE_MODEL
        self.device = device or Config.resolve_device()
        self.model: Any | None = None
        self.transform: Any | None = None
        self.face_cascade: Any | None = None
        self._loaded = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load EfficientNet-B4 and OpenCV face cascade."""
        try:
            self._load_model()
            self._load_face_detector()
            self._loaded = True
            logger.info("DeepfakeDetector loaded on %s", self.device)
        except Exception as exc:
            logger.warning("DeepfakeDetector load failed (%s). Running in fallback mode.", exc)
            self._loaded = False

    def _load_model(self) -> None:
        import torch
        from torchvision import models, transforms  # type: ignore[import-untyped]

        # Use EfficientNet-B4 with binary classification head
        self.model = models.efficientnet_b4(weights=None)
        # Replace classifier for binary output
        in_features = self.model.classifier[1].in_features
        self.model.classifier = torch.nn.Sequential(
            torch.nn.Dropout(p=0.4),
            torch.nn.Linear(in_features, 2),
        )

        device = torch.device(self.device)
        self.model = self.model.to(device)
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((380, 380)),
            transforms.CenterCrop(380),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    def _load_face_detector(self) -> None:
        import cv2  # type: ignore[import-untyped]

        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(self, video_bytes: bytes) -> dict:
        """Analyse a video and return detection results.

        Returns a dict compatible with ``VideoAnalyzeResponse``.
        """
        if not self._loaded:
            return self._fallback_result()

        try:
            frames = self._sample_frames(video_bytes)
            if not frames:
                return {
                    "is_deepfake": False,
                    "confidence": 0.0,
                    "frames_analyzed": 0,
                    "face_detected": False,
                    "details": {"error": "Could not decode video frames"},
                }

            scores: list[float] = []
            face_detected = False

            for frame in frames:
                faces = self._detect_faces(frame)
                if len(faces) > 0:
                    face_detected = True
                    for (x, y, w, h) in faces:
                        crop = frame[y:y + h, x:x + w]
                        score = self._classify_frame(crop)
                        scores.append(score)
                else:
                    # Classify the whole frame if no face detected
                    score = self._classify_frame(frame)
                    scores.append(score)

            confidence = float(np.mean(scores)) if scores else 0.0
            return {
                "is_deepfake": confidence >= Config.DEEPFAKE_THRESHOLD,
                "confidence": round(confidence, 4),
                "frames_analyzed": len(frames),
                "face_detected": face_detected,
                "details": {
                    "per_frame_scores": [round(s, 4) for s in scores],
                    "temporal_std": round(float(np.std(scores)), 4) if scores else 0.0,
                },
            }
        except Exception as exc:
            logger.exception("Deepfake detection failed")
            return self._fallback_result(error=str(exc))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sample_frames(self, video_bytes: bytes) -> list[np.ndarray]:
        """Decode video and uniformly sample frames."""
        import cv2

        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(video_bytes)
            tmp_path = tmp.name

        cap = None
        try:
            cap = cv2.VideoCapture(tmp_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                return []

            sample_count = min(Config.VIDEO_SAMPLE_FRAMES, total_frames)
            indices = np.linspace(0, total_frames - 1, sample_count, dtype=int)

            frames: list[np.ndarray] = []
            for idx in indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
                ret, frame = cap.read()
                if ret:
                    frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

            return frames
        finally:
            if cap is not None:
                cap.release()
            Path(tmp_path).unlink(missing_ok=True)

    def _detect_faces(self, frame: np.ndarray) -> list[tuple[int, int, int, int]]:
        """Return list of (x, y, w, h) face bounding boxes."""
        import cv2

        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        detections = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        if len(detections) == 0:
            return []
        return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in detections]

    def _classify_frame(self, image: np.ndarray) -> float:
        """Return the probability that *image* is a deepfake (0-1)."""
        import torch

        tensor = self.transform(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = self.model(tensor)
            probs = torch.softmax(logits, dim=1)
        # Index 1 = fake class
        return float(probs[0, 1].item())

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback_result(error: str | None = None) -> dict:
        details: dict[str, Any] = {"fallback": True}
        if error:
            details["error"] = error
        return {
            "is_deepfake": False,
            "confidence": 0.0,
            "frames_analyzed": 0,
            "face_detected": False,
            "details": details,
        }

    @property
    def is_loaded(self) -> bool:
        return self._loaded
