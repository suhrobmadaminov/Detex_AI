"""
Detex — Layer 2: Binoculars Zero-Shot Detection Client.

HTTP client for the ML detection service's Binoculars endpoint.
Binoculars uses the ratio of perplexity/cross-perplexity from two
related LLMs (observer + performer) to detect AI-generated text.

Based on: Hans et al., "Spotting LLMs With Binoculars", ICML 2024.
>90% TPR at 0.01% FPR. Zero-shot, no ESL bias.

Weight in ensemble: 25%
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings

logger = logging.getLogger('apps')


class BinocularsClient:
    """
    Client for Layer 2: Binoculars zero-shot AI detection.

    Makes HTTP calls to the ML detection service's /predict/binoculars endpoint.
    Implements retry logic, timeout handling, and circuit breaker pattern.
    """

    def __init__(self) -> None:
        self.base_url = settings.ML_DETECTION_SERVICE_URL
        self.timeout = settings.ML_REQUEST_TIMEOUT
        self.max_retries = settings.ML_MAX_RETRIES
        self._failure_count = 0
        self._circuit_threshold = 5

    def predict(self, windows: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Run Binoculars detection on sliding windows.

        The Binoculars score = PPL_observer(x) / CrossPPL_observer(performer_predictions(x))
        - For AI text: score ≈ 1.0 (both models agree)
        - For human text: score >> 1.0 (observer sees "surprises")

        Args:
            windows: List of sliding window dicts with 'text' key.

        Returns:
            Dict with ai_probability, window_scores, and details.
        """
        if self._failure_count >= self._circuit_threshold:
            logger.warning('Binoculars circuit breaker OPEN — returning neutral score')
            return {
                'ai_probability': 0.0,
                'window_scores': [0.5] * len(windows),
                'details': {'status': 'circuit_open'},
            }

        try:
            import httpx

            start_time = time.monotonic()

            for attempt in range(1, self.max_retries + 1):
                try:
                    response = httpx.post(
                        f'{self.base_url}/predict/binoculars',
                        json={
                            'windows': [{'text': w.get('text', ''), 'index': i}
                                        for i, w in enumerate(windows)],
                        },
                        timeout=self.timeout,
                    )
                    response.raise_for_status()

                    result = response.json()
                    self._failure_count = 0
                    elapsed_ms = int((time.monotonic() - start_time) * 1000)

                    window_scores = result.get('window_scores', [])
                    avg_score = sum(window_scores) / max(1, len(window_scores)) if window_scores else 0.5

                    logger.info('Binoculars completed: %.2f (%dms, %d windows)',
                                avg_score, elapsed_ms, len(windows))

                    return {
                        'ai_probability': round(avg_score, 4),
                        'window_scores': window_scores,
                        'details': {
                            'windows_processed': len(windows),
                            'processing_time_ms': elapsed_ms,
                            'model': 'mistral-7b-pair',
                        },
                    }

                except (httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                    logger.warning('Binoculars attempt %d/%d failed: %s', attempt, self.max_retries, exc)
                    if attempt < self.max_retries:
                        time.sleep(2 ** attempt)

            self._failure_count += 1
            logger.error('Binoculars failed after %d attempts', self.max_retries)

        except ImportError:
            logger.warning('httpx not available for Binoculars client')

        return {
            'ai_probability': 0.0,
            'window_scores': [0.5] * len(windows),
            'details': {'status': 'unavailable', 'error': 'Service not reachable'},
        }
