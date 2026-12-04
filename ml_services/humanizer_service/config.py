"""Configuration for the Humanizer ML service."""

from __future__ import annotations

import os


class MLConfig:
    """ML model and service configuration loaded from environment variables."""

    MODEL_NAME: str = os.getenv("HUMANIZER_MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.2")
    FALLBACK_MODEL_NAME: str = os.getenv("HUMANIZER_FALLBACK_MODEL", "distilgpt2")
    DEVICE: str = os.getenv("HUMANIZER_DEVICE", "auto")  # "auto", "cuda", "cpu"
    MAX_TOKENS: int = int(os.getenv("HUMANIZER_MAX_TOKENS", "1024"))
    TEMPERATURE: float = float(os.getenv("HUMANIZER_TEMPERATURE", "0.7"))
    TOP_P: float = float(os.getenv("HUMANIZER_TOP_P", "0.9"))
    REPETITION_PENALTY: float = float(os.getenv("HUMANIZER_REPETITION_PENALTY", "1.15"))

    EMBEDDING_MODEL: str = os.getenv(
        "HUMANIZER_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )

    HOST: str = os.getenv("HUMANIZER_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("HUMANIZER_PORT", "8001"))

    USE_VLLM: bool = os.getenv("HUMANIZER_USE_VLLM", "false").lower() == "true"

    @classmethod
    def resolve_device(cls) -> str:
        """Resolve the effective device string."""
        if cls.DEVICE != "auto":
            return cls.DEVICE
        try:
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"
