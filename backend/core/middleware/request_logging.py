"""
Detex — Request Logging Middleware.

Logs method, path, user, status_code, and duration_ms for every request.
"""

from __future__ import annotations

import logging
import time
from typing import Callable

from django.http import HttpRequest, HttpResponse

from core.utils import get_client_ip

logger = logging.getLogger('apps')


class RequestLoggingMiddleware:
    """Middleware that logs every HTTP request with timing information."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        start_time = time.monotonic()

        response = self.get_response(request)

        duration_ms = (time.monotonic() - start_time) * 1000

        # Skip static/media file requests and health checks
        path = request.path
        if path.startswith(('/static/', '/media/', '/api/health/')):
            return response

        user = getattr(request, 'user', None)
        user_id = getattr(user, 'id', 'anonymous') if user and user.is_authenticated else 'anonymous'
        client_ip = get_client_ip(request)

        log_level = logging.WARNING if response.status_code >= 400 else logging.INFO
        logger.log(
            log_level,
            '%s %s → %d (%.0fms) user=%s ip=%s',
            request.method,
            path,
            response.status_code,
            duration_ms,
            user_id,
            client_ip,
        )

        return response
