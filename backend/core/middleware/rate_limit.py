"""
Detex — Rate Limit Middleware.

Redis-based per-IP rate limiting for anonymous users,
per-user for authenticated users. Acts as a global safety net
beyond DRF throttling.
"""

from __future__ import annotations

import time
from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

from core.utils import get_client_ip


class RateLimitMiddleware:
    """
    Global rate-limiting middleware using Redis.

    Applies a generous limit (300 req/min for authenticated, 60 req/min for anonymous)
    as a global safety net. Fine-grained throttling is handled by DRF throttle classes.
    """

    ANON_RATE = 60       # requests per minute for anonymous
    AUTH_RATE = 300       # requests per minute for authenticated
    WINDOW = 60          # seconds

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response
        self._redis = None

    def _get_redis(self):
        if self._redis is None:
            try:
                from django.core.cache import caches
                self._redis = caches['rate_limit']
            except Exception:
                self._redis = False
        return self._redis

    def __call__(self, request: HttpRequest) -> HttpResponse:
        # Skip rate limiting for static files, health checks, and admin
        path = request.path
        if path.startswith(('/static/', '/media/', '/api/health/', '/admin/')):
            return self.get_response(request)

        redis = self._get_redis()
        if not redis:
            return self.get_response(request)

        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            key = f'global_ratelimit:user:{user.id}'
            rate = self.AUTH_RATE
        else:
            key = f'global_ratelimit:ip:{get_client_ip(request)}'
            rate = self.ANON_RATE

        try:
            current = redis.get(key)
            if current is not None and int(current) >= rate:
                return JsonResponse(
                    {
                        'error': {
                            'code': 'API_RATE_LIMIT',
                            'message': 'Too many requests. Please slow down.',
                            'details': {'retry_after': self.WINDOW},
                        }
                    },
                    status=429,
                )

            pipe_key = key
            current_count = redis.get(pipe_key)
            if current_count is None:
                redis.set(pipe_key, 1, timeout=self.WINDOW)
            else:
                redis.incr(pipe_key)
        except Exception:
            pass  # If Redis is down, don't block requests

        return self.get_response(request)
