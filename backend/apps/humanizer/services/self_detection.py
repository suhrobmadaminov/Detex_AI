"""
Detex — Humanizer Self-Detection Service.

Runs the own detection engine on humanized text to verify
that it passes AI detection. Part of the self-detection loop.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger('apps')


class SelfDetector:
    """
    Runs Detex's own detection pipeline on humanized text.

    If AI score > target (20%), signals that another iteration is needed.
    """

    def detect(self, text: str) -> float:
        """
        Run detection on text and return AI percentage.

        Args:
            text: Text to analyze.

        Returns:
            AI percentage (0-100).
        """
        try:
            from apps.detection.services.preprocessor import TextPreprocessor
            from apps.detection.services.ensemble import DetectionEnsemble

            preprocessor = TextPreprocessor()
            preprocessed = preprocessor.preprocess(text)

            ensemble = DetectionEnsemble()
            result = ensemble.run(
                text=preprocessed['text'],
                sentences=preprocessed['sentences'],
                language=preprocessed['language'],
            )

            return result.get('ai_percentage', 50.0)

        except Exception as exc:
            logger.warning('Self-detection failed, returning 50%%: %s', exc)
            return 50.0

    def passes_threshold(self, text: str, target: float = 20.0) -> bool:
        """
        Check if text passes the AI detection threshold.

        Args:
            text: Text to check.
            target: Maximum acceptable AI score (default 20%).

        Returns:
            True if text passes (AI score <= target).
        """
        score = self.detect(text)
        return score <= target
