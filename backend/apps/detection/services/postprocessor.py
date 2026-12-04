"""
Detex — Output Post-processor Service.

Applies output mapping (bias toward false negatives),
computes confidence, classifies documents, and enforces thresholds.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from core.constants import CLASSIFICATION_THRESHOLDS

logger = logging.getLogger('apps')


class OutputMapper:
    """
    Post-processes raw detection scores for final output.

    Applies calibration bias toward false negatives (following GPTZero approach)
    to minimize incorrect AI accusations.
    """

    @staticmethod
    def compute_confidence(layer_results: dict[str, dict]) -> str:
        """
        Determine confidence level based on layer agreement.

        High confidence: layers agree, extreme scores → error rate < 2%
        Medium confidence: moderate agreement → error rate ~10%
        Low confidence: layers disagree → error rate > 14%

        Args:
            layer_results: Dict of layer name → result dict with ai_probability.

        Returns:
            Confidence level string: 'high', 'medium', or 'low'.
        """
        scores = [
            r['ai_probability']
            for r in layer_results.values()
            if isinstance(r, dict) and 'ai_probability' in r
        ]

        if len(scores) < 2:
            return 'low'

        variance = float(np.var(scores))
        mean_score = float(np.mean(scores))

        if variance < CLASSIFICATION_THRESHOLDS['confidence_high'] and (
            mean_score > 0.8 or mean_score < 0.2
        ):
            return 'high'
        elif variance < CLASSIFICATION_THRESHOLDS['confidence_medium']:
            return 'medium'
        else:
            return 'low'

    @staticmethod
    def apply_output_mapping(raw_score: float, confidence: str) -> float:
        """
        Apply output mapping with bias toward false negatives.

        When confidence is low/medium, shift scores toward "human"
        to reduce false AI accusations.

        Args:
            raw_score: Raw weighted ensemble AI score (0-1).
            confidence: Confidence level string.

        Returns:
            Calibrated AI score (0-1).
        """
        if confidence == 'low':
            calibrated = raw_score * 0.7  # Strong bias toward human
        elif confidence == 'medium':
            calibrated = raw_score * 0.85  # Moderate bias
        else:
            calibrated = raw_score  # No bias for high confidence

        return max(0.0, min(1.0, calibrated))

    @staticmethod
    def classify_document(
        calibrated_score: float,
        paraphrase_detected: bool = False,
    ) -> str:
        """
        Classify the document based on the calibrated AI score.

        Categories:
        - 'human': < 15% AI
        - 'mixed': 15-40% AI
        - 'ai_paraphrased': > 40% AI with paraphrase detection
        - 'ai': > 40% AI without paraphrase

        Args:
            calibrated_score: Post-calibration AI score (0-1).
            paraphrase_detected: Whether Layer 4 detected paraphrasing.

        Returns:
            Classification string.
        """
        if calibrated_score < CLASSIFICATION_THRESHOLDS['human_max']:
            return 'human'
        elif calibrated_score < CLASSIFICATION_THRESHOLDS['mixed_max']:
            return 'mixed'
        elif paraphrase_detected:
            return 'ai_paraphrased'
        else:
            return 'ai'

    @staticmethod
    def score_to_label(score: float) -> str:
        """Convert a 0-1 AI probability score to a human-readable label."""
        if score < CLASSIFICATION_THRESHOLDS['human_max']:
            return 'human'
        elif score < CLASSIFICATION_THRESHOLDS['mixed_max']:
            return 'mixed'
        else:
            return 'ai'

    def process(self, layer_results: dict[str, dict], raw_score: float) -> dict[str, Any]:
        """
        Full post-processing pipeline.

        Args:
            layer_results: Per-layer result dicts.
            raw_score: Raw weighted ensemble score.

        Returns:
            Final result dict with all scores, classification, and confidence.
        """
        confidence = self.compute_confidence(layer_results)
        calibrated_score = self.apply_output_mapping(raw_score, confidence)

        paraphrase_result = layer_results.get('paraphrase', {})
        paraphrase_detected = (
            isinstance(paraphrase_result, dict)
            and paraphrase_result.get('detected', False)
        )

        classification = self.classify_document(calibrated_score, paraphrase_detected)

        return {
            'ai_percentage': round(calibrated_score * 100, 1),
            'human_percentage': round((1 - calibrated_score) * 100, 1),
            'classification': classification,
            'confidence': confidence,
            'raw_score': round(raw_score, 4),
            'calibrated_score': round(calibrated_score, 4),
        }
