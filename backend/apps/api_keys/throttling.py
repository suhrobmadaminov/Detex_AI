"""
Detex -- API Key Throttling.

Per-key rate limiting based on the user's subscription plan.
"""

from __future__ import annotations

import logging

from django.core.cache import cache
from rest_framework.request import Request
from rest_framework.throttling import BaseThrottle

from .models import APIKey

logger = logging.getLogger(__name__)


# Rate limits per plan (requests per minute)
PLAN_RATE_LIMITS: dict[str, int] = {
    'free': 10,
    'basic': 60,
    'pro': 300,
    'enterprise': 1000,
}

DEFAULT_RATE_LIMIT = 10
THROTTLE_CACHE_PREFIX = 'api_throttle:'
THROTTLE_WINDOW = 60  # seconds


class APIKeyThrottle(BaseThrottle):
    """
    Per-API-key rate limiting based on the user's subscription plan.

    Checks the number of requests made with a specific API key within
    a rolling window (default: 60 seconds). The allowed rate depends
    on the user's plan.

    Usage in DRF settings::

        REST_FRAMEWORK = {
            'DEFAULT_THROTTLE_CLASSES': [
                'apps.api_keys.throttling.APIKeyThrottle',
            ],
        }

    Or per-view::

        class MyView(APIView):
            throttle_classes = [APIKeyThrottle]
    """

    def allow_request(self, request: Request, view) -> bool:
        """
        Determine if the request should be allowed based on per-key rate limits.

        Returns True if the request is allowed, False if rate-limited.
        Only applies to requests authenticated via API key.
        """
        # Only throttle API key authenticated requests
        if not isinstance(getattr(request, 'auth', None), APIKey):
            return True

        api_key: APIKey = request.auth
        rate_limit = self._get_rate_limit(request)
        cache_key = f'{THROTTLE_CACHE_PREFIX}{api_key.id}'

        # Get current request count
        request_count = cache.get(cache_key, 0)

        if request_count >= rate_limit:
            self._wait_duration = THROTTLE_WINDOW
            logger.info(
                'API key %s rate limited (%d/%d requests)',
                api_key.prefix, request_count, rate_limit,
            )
            return False

        # Increment counter
        if request_count == 0:
            cache.set(cache_key, 1, THROTTLE_WINDOW)
        else:
            cache.incr(cache_key)

        return True

    def wait(self) -> float | None:
        """Return the number of seconds to wait before the next request."""
        return getattr(self, '_wait_duration', THROTTLE_WINDOW)

    def _get_rate_limit(self, request: Request) -> int:
        """
        Determine the rate limit for the current request based on user plan.

        Checks the user's billing plan if available, otherwise falls
        back to the default rate limit.
        """
        try:
            user = request.user
            # Try to get user's plan from billing app
            if hasattr(user, 'subscription'):
                plan_name = getattr(user.subscription, 'plan_name', 'free')
                return PLAN_RATE_LIMITS.get(plan_name, DEFAULT_RATE_LIMIT)
            if hasattr(user, 'plan'):
                plan_name = getattr(user.plan, 'name', 'free')
                return PLAN_RATE_LIMITS.get(plan_name, DEFAULT_RATE_LIMIT)
        except Exception:
            logger.debug('Could not determine user plan, using default rate limit.')

        return DEFAULT_RATE_LIMIT
