"""
Detex ML Detection Service — Configuration.
"""

from __future__ import annotations

import os


class MLConfig:
    """ML service configuration."""

    # Device
    DEVICE: str = os.getenv('DEVICE', 'cpu')

    # Statistical model
    STATISTICAL_MODEL: str = os.getenv('STATISTICAL_MODEL', 'distilgpt2')

    # Classifier model
    CLASSIFIER_MODEL: str = os.getenv('CLASSIFIER_MODEL', 'xlm-roberta-base')

    # Binoculars models (Phase 2)
    BINOCULARS_OBSERVER: str = os.getenv('BINOCULARS_OBSERVER', '')
    BINOCULARS_PERFORMER: str = os.getenv('BINOCULARS_PERFORMER', '')

    # Paraphrase model (Phase 2)
    PARAPHRASE_MODEL: str = os.getenv('PARAPHRASE_MODEL', '')

    # Inference settings
    MAX_SEQUENCE_LENGTH: int = int(os.getenv('MAX_SEQUENCE_LENGTH', '512'))
    BATCH_SIZE: int = int(os.getenv('BATCH_SIZE', '8'))

    # Server
    HOST: str = os.getenv('HOST', '0.0.0.0')
    PORT: int = int(os.getenv('PORT', '8001'))
    WORKERS: int = int(os.getenv('WORKERS', '1'))


config = MLConfig()
