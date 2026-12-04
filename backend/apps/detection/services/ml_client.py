"""
Detex — ML Service Client.

HTTP client for communicating with FastAPI ML microservices.
Implements retry logic, circuit breaker, and timeout handling.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings

logger = logging.getLogger('apps')


class MLServiceClient:
    """
    HTTP client for Detex ML microservices.

    Handles communication with FastAPI services for detection,
    humanization, and media analysis with retry and circuit breaker logic.
    """

    def __init__(self) -> None:
        self.detection_url = settings.ML_DETECTION_SERVICE_URL
        self.humanizer_url = settings.ML_HUMANIZER_SERVICE_URL
        self.media_url = settings.ML_MEDIA_SERVICE_URL
        self.timeout = settings.ML_REQUEST_TIMEOUT
        self.max_retries = settings.ML_MAX_RETRIES
        self._circuit_breaker_failures: dict[str, int] = {}
        self._circuit_breaker_threshold = 5

    def _is_circuit_open(self, service: str) -> bool:
        """Check if circuit breaker is open for a service."""
        return self._circuit_breaker_failures.get(service, 0) >= self._circuit_breaker_threshold

    def _record_failure(self, service: str) -> None:
        """Record a failure for circuit breaker tracking."""
        self._circuit_breaker_failures[service] = self._circuit_breaker_failures.get(service, 0) + 1

    def _record_success(self, service: str) -> None:
        """Reset failure count on success."""
        self._circuit_breaker_failures[service] = 0

    def _make_request(self, url: str, data: dict, service_name: str) -> dict[str, Any]:
        """
        Make HTTP POST request to ML service with retry logic.

        Args:
            url: Full URL to the ML service endpoint.
            data: Request payload.
            service_name: Name for logging and circuit breaker.

        Returns:
            Response data as dict.

        Raises:
            MLServiceUnavailableError if service is down.
        """
        if self._is_circuit_open(service_name):
            logger.error('Circuit breaker OPEN for %s — skipping request', service_name)
            from core.exceptions import DetexAPIException
            raise DetexAPIException(
                code='ML_SERVICE_UNAVAILABLE',
                message=f'ML service {service_name} is temporarily unavailable.',
            )

        import httpx

        last_exception = None
        for attempt in range(1, self.max_retries + 1):
            try:
                start_time = time.monotonic()
                response = httpx.post(
                    url,
                    json=data,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                self._record_success(service_name)
                logger.info(
                    'ML %s request successful (attempt %d, %dms)',
                    service_name, attempt, elapsed_ms,
                )
                return response.json()

            except httpx.TimeoutException as exc:
                last_exception = exc
                logger.warning(
                    'ML %s timeout on attempt %d/%d',
                    service_name, attempt, self.max_retries,
                )
            except httpx.HTTPStatusError as exc:
                last_exception = exc
                logger.warning(
                    'ML %s HTTP %d on attempt %d/%d',
                    service_name, exc.response.status_code, attempt, self.max_retries,
                )
            except Exception as exc:
                last_exception = exc
                logger.warning(
                    'ML %s error on attempt %d/%d: %s',
                    service_name, attempt, self.max_retries, exc,
                )

            if attempt < self.max_retries:
                wait = 2 ** attempt  # Exponential backoff
                time.sleep(wait)

        self._record_failure(service_name)
        logger.error('ML %s failed after %d attempts', service_name, self.max_retries)

        from core.exceptions import DetexAPIException
        raise DetexAPIException(
            code='ML_SERVICE_UNAVAILABLE',
            message=f'ML detection service is temporarily unavailable. Please try again later.',
        )

    def predict_full(self, text: str, language: str = 'auto', layers: list[str] | None = None) -> dict:
        """
        Run full detection prediction via ML service.

        Args:
            text: Text to analyze.
            language: Language code or 'auto'.
            layers: List of layers to run. Default: all.

        Returns:
            Detection results from all requested layers.
        """
        if layers is None:
            layers = ['statistical', 'classifier']  # MVP: only layers 1 and 3

        return self._make_request(
            url=f'{self.detection_url}/predict',
            data={
                'text': text,
                'language': language,
                'layers': layers,
            },
            service_name='detection',
        )

    def predict_statistical(self, text: str, sentences: list[str]) -> dict:
        """Run Layer 1 (Statistical) prediction."""
        return self._make_request(
            url=f'{self.detection_url}/predict/statistical',
            data={'text': text, 'sentences': sentences},
            service_name='detection-statistical',
        )

    def predict_classifier(self, windows: list[dict], language: str = 'en') -> dict:
        """Run Layer 3 (Classifier) prediction on sliding windows."""
        return self._make_request(
            url=f'{self.detection_url}/predict/classifier',
            data={'windows': windows, 'language': language},
            service_name='detection-classifier',
        )

    def check_health(self) -> dict:
        """Check ML service health status."""
        try:
            import httpx
            response = httpx.get(f'{self.detection_url}/health', timeout=5)
            return response.json()
        except Exception as exc:
            return {'status': 'unhealthy', 'error': str(exc)}
