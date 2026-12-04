"""
Detex — Layer 4: Paraphrase/Humanizer Detector Client.

HTTP client for the ML detection service's paraphrase endpoint.
Uses DeBERTa-v3-large to detect AI text that has been
processed through humanizers/paraphrasers.

Based on: Turnitin AIR-1, GPTZero Paraphraser Shield.

Activated ONLY if Layer 3 detects ≥15% AI content.
Weight in ensemble: 20%
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings

logger = logging.getLogger('apps')


class ParaphraseClient:
    """
    Client for Layer 4: Paraphrase/Humanizer detection.

    Detects AI text that has been paraphrased or run through humanizer tools.
    Only activated when Layer 3 (classifier) detects significant AI content.
    """

    ACTIVATION_THRESHOLD = 0.15  # Only run if Layer 3 score > 15%

    def __init__(self) -> None:
        self.base_url = settings.ML_DETECTION_SERVICE_URL
        self.timeout = settings.ML_REQUEST_TIMEOUT
        self.max_retries = settings.ML_MAX_RETRIES

    def should_activate(self, classifier_score: float) -> bool:
        """
        Check if Layer 4 should be activated.

        Args:
            classifier_score: AI probability from Layer 3 (0-1).

        Returns:
            True if classifier score exceeds activation threshold.
        """
        return classifier_score > self.ACTIVATION_THRESHOLD

    def predict(self, windows: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Run paraphrase detection on sliding windows.

        Classifies text into three categories:
        - original_human: Genuinely human-written
        - original_ai: Pure AI-generated (not paraphrased)
        - ai_paraphrased: AI text that was processed through a humanizer

        Args:
            windows: List of sliding window dicts with 'text' key.

        Returns:
            Dict with ai_probability, detected flag, and details.
        """
        try:
            import httpx

            start_time = time.monotonic()

            for attempt in range(1, self.max_retries + 1):
                try:
                    response = httpx.post(
                        f'{self.base_url}/predict/paraphrase',
                        json={
                            'windows': [{'text': w.get('text', ''), 'index': i}
                                        for i, w in enumerate(windows)],
                        },
                        timeout=self.timeout,
                    )
                    response.raise_for_status()

                    result = response.json()
                    elapsed_ms = int((time.monotonic() - start_time) * 1000)

                    ai_prob = result.get('ai_probability', 0.0)
                    paraphrase_detected = result.get('paraphrase_detected', False)

                    logger.info(
                        'Paraphrase detector completed: %.2f, detected=%s (%dms)',
                        ai_prob, paraphrase_detected, elapsed_ms,
                    )

                    return {
                        'ai_probability': round(ai_prob, 4),
                        'detected': paraphrase_detected,
                        'details': {
                            'windows_processed': len(windows),
                            'processing_time_ms': elapsed_ms,
                            'paraphrase_signatures': result.get('signatures', []),
                            'model': 'deberta-v3-large',
                        },
                    }

                except (httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                    logger.warning('Paraphrase attempt %d/%d failed: %s', attempt, self.max_retries, exc)
                    if attempt < self.max_retries:
                        time.sleep(2 ** attempt)

            logger.error('Paraphrase detector failed after %d attempts', self.max_retries)

        except ImportError:
            logger.warning('httpx not available for Paraphrase client')

        return {
            'ai_probability': 0.0,
            'detected': False,
            'details': {'status': 'unavailable'},
        }

    def predict_or_skip(self, windows: list[dict], classifier_score: float) -> dict[str, Any]:
        """
        Run paraphrase detection only if activation threshold is met.

        Args:
            windows: Sliding windows.
            classifier_score: Layer 3 AI probability.

        Returns:
            Detection result or skip result.
        """
        if not self.should_activate(classifier_score):
            return {
                'ai_probability': 0.0,
                'detected': False,
                'details': {
                    'status': 'skipped',
                    'reason': f'Classifier score ({classifier_score:.2f}) below threshold ({self.ACTIVATION_THRESHOLD})',
                },
            }
        return self.predict(windows)
