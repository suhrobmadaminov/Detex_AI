"""
Detex — Layer 3: Supervised Transformer Classifier Client.

HTTP client for the ML detection service's classifier endpoint.
Sends sliding windows for XLM-RoBERTa-based binary classification
and receives per-window AI probability scores.

Based on: Turnitin AIW-2 architecture (sliding window + sentence aggregation).

Weight in ensemble: 35%
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings

logger = logging.getLogger('apps')


class ClassifierClient:
    """
    Client for Layer 3: Supervised XLM-RoBERTa classifier.

    Sends sliding windows to the ML service's /predict/classifier endpoint.
    Receives per-window AI probability scores for sentence-level aggregation.
    """

    def __init__(self) -> None:
        self.base_url = settings.ML_DETECTION_SERVICE_URL
        self.timeout = settings.ML_REQUEST_TIMEOUT
        self.max_retries = settings.ML_MAX_RETRIES
        self._failure_count = 0
        self._circuit_threshold = 5

    def predict(self, windows: list[dict[str, Any]], language: str = 'en') -> dict[str, Any]:
        """
        Run classifier prediction on sliding windows.

        Args:
            windows: List of sliding window dicts with 'text' key.
            language: Detected language code for language-specific adjustments.

        Returns:
            Dict with ai_probability, window_scores, and details.
        """
        if self._failure_count >= self._circuit_threshold:
            logger.warning('Classifier circuit breaker OPEN — returning neutral score')
            return self._fallback_response(windows)

        try:
            import httpx

            start_time = time.monotonic()

            for attempt in range(1, self.max_retries + 1):
                try:
                    response = httpx.post(
                        f'{self.base_url}/predict/classifier',
                        json={
                            'windows': [{'text': w.get('text', ''), 'index': i}
                                        for i, w in enumerate(windows)],
                            'language': language,
                        },
                        timeout=self.timeout,
                    )
                    response.raise_for_status()

                    result = response.json()
                    self._failure_count = 0
                    elapsed_ms = int((time.monotonic() - start_time) * 1000)

                    window_scores = result.get('window_scores', [])
                    avg_score = sum(window_scores) / max(1, len(window_scores)) if window_scores else 0.5

                    logger.info('Classifier completed: %.2f (%dms, %d windows)',
                                avg_score, elapsed_ms, len(windows))

                    return {
                        'ai_probability': round(avg_score, 4),
                        'window_scores': window_scores,
                        'details': {
                            'windows_processed': len(windows),
                            'processing_time_ms': elapsed_ms,
                            'model_version': result.get('model_version', 'xlm-r-v1.0'),
                        },
                    }

                except (httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                    logger.warning('Classifier attempt %d/%d failed: %s', attempt, self.max_retries, exc)
                    if attempt < self.max_retries:
                        time.sleep(2 ** attempt)

            self._failure_count += 1
            logger.error('Classifier failed after %d attempts', self.max_retries)

        except ImportError:
            logger.warning('httpx not available for Classifier client')

        return self._fallback_response(windows)

    @staticmethod
    def _fallback_response(windows: list[dict]) -> dict[str, Any]:
        """Return neutral fallback when ML service is unavailable."""
        return {
            'ai_probability': 0.5,
            'window_scores': [0.5] * len(windows),
            'details': {'status': 'fallback', 'error': 'ML service unavailable'},
        }
