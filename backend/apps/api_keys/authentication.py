"""
Detex -- API Key Authentication.

Custom DRF authentication backend that validates API keys
from the X-API-Key header using prefix-based lookup and SHA-256 verification.
"""

from __future__ import annotations

import logging

from django.core.cache import cache
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from .models import APIKey

logger = logging.getLogger(__name__)

# Cache TTL for API key lookups (5 minutes)
API_KEY_CACHE_TTL = 300
API_KEY_CACHE_PREFIX = 'apikey:'


class APIKeyAuthentication(BaseAuthentication):
    """
    Authenticate requests using the X-API-Key header.

    Flow:
    1. Extract key from the X-API-Key header.
    2. Extract the prefix (first 8 chars after 'dtx_' marker).
    3. Look up candidate keys by prefix (cached).
    4. Verify the full key via SHA-256 hash comparison.
    5. Check key validity (active, not expired).
    6. Attach the key's user to the request.

    Usage in DRF settings::

        REST_FRAMEWORK = {
            'DEFAULT_AUTHENTICATION_CLASSES': [
                'apps.api_keys.authentication.APIKeyAuthentication',
                ...
            ],
        }
    """

    HEADER_NAME = 'X-API-Key'
    KEYWORD = 'dtx_'

    def authenticate(self, request: Request):
        """
        Authenticate the request and return (user, api_key) or None.

        Returns None if the X-API-Key header is not present (allowing
        other authentication backends to attempt authentication).

        Raises:
            AuthenticationFailed: If the key is present but invalid.
        """
        api_key_string = self._get_key_from_header(request)
        if api_key_string is None:
            return None

        api_key = self._validate_key(api_key_string)

        # Update last used timestamp (non-blocking)
        api_key.record_usage()

        return (api_key.user, api_key)

    def authenticate_header(self, request: Request) -> str:
        """Return the header name for WWW-Authenticate."""
        return self.HEADER_NAME

    def _get_key_from_header(self, request: Request) -> str | None:
        """
        Extract the API key string from the request headers.

        Checks both X-API-Key and HTTP_X_API_KEY formats.
        """
        key = request.META.get('HTTP_X_API_KEY', '')
        if not key:
            # Also check the direct header (some frameworks pass it differently)
            key = request.headers.get(self.HEADER_NAME, '')

        return key if key else None

    def _validate_key(self, key_string: str) -> APIKey:
        """
        Validate the API key string and return the corresponding APIKey object.

        Uses prefix-based lookup with cache acceleration and SHA-256 verification.

        Args:
            key_string: The full API key string.

        Returns:
            The validated APIKey model instance.

        Raises:
            AuthenticationFailed: If the key is invalid, inactive, or expired.
        """
        if not key_string.startswith(self.KEYWORD):
            raise AuthenticationFailed('Invalid API key format.')

        # Extract prefix for lookup (first 8 chars of the full key)
        prefix = key_string[:8]
        hashed_key = APIKey.hash_key(key_string)

        # Try cache first
        cache_key = f'{API_KEY_CACHE_PREFIX}{prefix}'
        cached_key_id = cache.get(cache_key)

        if cached_key_id:
            try:
                api_key = APIKey.objects.select_related('user').get(
                    id=cached_key_id,
                    hashed_key=hashed_key,
                )
            except APIKey.DoesNotExist:
                # Cache stale, fall through to DB lookup
                cache.delete(cache_key)
                api_key = self._lookup_from_db(prefix, hashed_key, cache_key)
        else:
            api_key = self._lookup_from_db(prefix, hashed_key, cache_key)

        # Validate key status
        if not api_key.is_active:
            raise AuthenticationFailed('API key has been revoked.')

        if api_key.is_expired:
            raise AuthenticationFailed('API key has expired.')

        return api_key

    def _lookup_from_db(
        self, prefix: str, hashed_key: str, cache_key: str,
    ) -> APIKey:
        """
        Look up an API key from the database by prefix and hash.

        Caches the result on successful lookup.
        """
        try:
            api_key = APIKey.objects.select_related('user').get(
                prefix=prefix,
                hashed_key=hashed_key,
            )
        except APIKey.DoesNotExist:
            logger.warning('API key lookup failed for prefix: %s', prefix)
            raise AuthenticationFailed('Invalid API key.')
        except APIKey.MultipleObjectsReturned:
            # Extremely unlikely with SHA-256, but handle gracefully
            logger.error('Multiple API keys found for prefix: %s', prefix)
            raise AuthenticationFailed('API key conflict. Contact support.')

        # Cache the key ID for future lookups
        cache.set(cache_key, str(api_key.id), API_KEY_CACHE_TTL)

        return api_key
