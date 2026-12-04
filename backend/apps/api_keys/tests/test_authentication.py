"""
Detex — API Key Authentication Tests.

Tests for APIKeyAuthentication with valid, revoked, expired, and missing keys.
"""

from datetime import timedelta

from django.test import TestCase
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIRequestFactory

from apps.accounts.models import User
from apps.api_keys.authentication import APIKeyAuthentication
from apps.api_keys.models import APIKey


class APIKeyAuthenticationTests(TestCase):
    """Tests for the APIKeyAuthentication class."""

    def setUp(self):
        """Create a test user and API key."""
        self.factory = APIRequestFactory()
        self.auth = APIKeyAuthentication()
        self.user = User.objects.create_user(
            email='auth@example.com',
            password='Pass1234!',
        )
        self.full_key, self.hashed_key = APIKey.generate_key()
        self.api_key = APIKey.objects.create(
            user=self.user,
            name='Auth Test Key',
            prefix=self.full_key[:8],
            hashed_key=self.hashed_key,
            is_active=True,
        )

    def test_valid_key_authenticates(self):
        """A valid API key should authenticate successfully."""
        request = self.factory.get('/', HTTP_X_API_KEY=self.full_key)
        result = self.auth.authenticate(request)
        self.assertIsNotNone(result)
        user, key = result
        self.assertEqual(user, self.user)
        self.assertEqual(key.id, self.api_key.id)

    def test_revoked_key_raises(self):
        """A revoked API key should raise AuthenticationFailed."""
        self.api_key.is_active = False
        self.api_key.save(update_fields=['is_active'])
        request = self.factory.get('/', HTTP_X_API_KEY=self.full_key)
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(request)

    def test_expired_key_raises(self):
        """An expired API key should raise AuthenticationFailed."""
        from django.utils import timezone
        self.api_key.expires_at = timezone.now() - timedelta(hours=1)
        self.api_key.save(update_fields=['expires_at'])
        request = self.factory.get('/', HTTP_X_API_KEY=self.full_key)
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(request)

    def test_missing_key_returns_none(self):
        """Missing X-API-Key header should return None (allow fallback)."""
        request = self.factory.get('/')
        result = self.auth.authenticate(request)
        self.assertIsNone(result)

    def test_invalid_key_format_raises(self):
        """A key without the dtx_ prefix should raise AuthenticationFailed."""
        request = self.factory.get('/', HTTP_X_API_KEY='invalid_key_format')
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(request)

    def test_wrong_key_raises(self):
        """An incorrect key with valid prefix format should raise AuthenticationFailed."""
        request = self.factory.get('/', HTTP_X_API_KEY='dtx_this_is_a_completely_wrong_key_value')
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(request)

    def test_authenticate_header_returns_header_name(self):
        """authenticate_header should return 'X-API-Key'."""
        request = self.factory.get('/')
        header = self.auth.authenticate_header(request)
        self.assertEqual(header, 'X-API-Key')
