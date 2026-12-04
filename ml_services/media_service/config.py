"""Configuration for the Media Analysis ML service."""

from __future__ import annotations

import os


class Config:
    """Service configuration loaded from environment variables."""

    # Device
    DEVICE: str = os.getenv("MEDIA_DEVICE", "auto")

    # Model identifiers / paths
    DEEPFAKE_MODEL: str = os.getenv(
        "DEEPFAKE_MODEL", "google/efficientnet-b4"
    )
    VOICE_CLONE_MODEL: str = os.getenv(
        "VOICE_CLONE_MODEL", "facebook/wav2vec2-base-960h"
    )
    AI_IMAGE_MODEL: str = os.getenv(
        "AI_IMAGE_MODEL", "google/vit-large-patch16-224"
    )

    # Detection thresholds (probability above which content is flagged)
    DEEPFAKE_THRESHOLD: float = float(os.getenv("DEEPFAKE_THRESHOLD", "0.5"))
    VOICE_CLONE_THRESHOLD: float = float(os.getenv("VOICE_CLONE_THRESHOLD", "0.5"))
    AI_IMAGE_THRESHOLD: float = float(os.getenv("AI_IMAGE_THRESHOLD", "0.5"))

    # Upload limits (bytes)
    MAX_VIDEO_SIZE: int = int(os.getenv("MAX_VIDEO_SIZE", str(200 * 1024 * 1024)))  # 200 MB
    MAX_AUDIO_SIZE: int = int(os.getenv("MAX_AUDIO_SIZE", str(50 * 1024 * 1024)))   # 50 MB
    MAX_IMAGE_SIZE: int = int(os.getenv("MAX_IMAGE_SIZE", str(20 * 1024 * 1024)))   # 20 MB

    # Server
    HOST: str = os.getenv("MEDIA_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("MEDIA_PORT", "8003"))

    # Frame sampling for video analysis
    VIDEO_SAMPLE_FRAMES: int = int(os.getenv("VIDEO_SAMPLE_FRAMES", "16"))

    @classmethod
    def resolve_device(cls) -> str:
        if cls.DEVICE != "auto":
            return cls.DEVICE
        try:
            import torch
            return "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"
