"""
Detex — API Keys Model Tests.

Tests for APIKey.generate_key(), is_valid property, and related behavior.
"""

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.api_keys.models import APIKey


class APIKeyGenerateKeyTests(TestCase):
    """Tests for APIKey.generate_key() class method."""

    def test_generate_key_returns_tuple(self):
        """generate_key should return a tuple of (full_key, hashed_key)."""
        full_key, hashed_key = APIKey.generate_key()
        self.assertIsInstance(full_key, str)
        self.assertIsInstance(hashed_key, str)

    def test_generated_key_has_dtx_prefix(self):
        """Generated full key should start with 'dtx_' prefix."""
        full_key, _ = APIKey.generate_key()
        self.assertTrue(full_key.startswith('dtx_'))

    def test_generated_hash_is_64_chars(self):
        """Hashed key should be 64 characters (SHA-256 hex digest)."""
        _, hashed_key = APIKey.generate_key()
        self.assertEqual(len(hashed_key), 64)

    def test_generated_keys_are_unique(self):
        """Multiple calls should produce unique keys."""
        key1, hash1 = APIKey.generate_key()
        key2, hash2 = APIKey.generate_key()
        self.assertNotEqual(key1, key2)
        self.assertNotEqual(hash1, hash2)

    def test_hash_key_consistency(self):
        """hash_key should produce consistent results for the same input."""
        full_key, hashed = APIKey.generate_key()
        self.assertEqual(APIKey.hash_key(full_key), hashed)


class APIKeyIsValidPropertyTests(TestCase):
    """Tests for the APIKey.is_valid property."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='apikey@example.com',
            password='Pass1234!',
        )

    def test_active_non_expired_key_is_valid(self):
        """An active key without expiry should be valid."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Test Key',
            prefix=full_key[:8],
            hashed_key=hashed,
            is_active=True,
            expires_at=None,
        )
        self.assertTrue(key.is_valid)

    def test_active_future_expiry_is_valid(self):
        """An active key with future expiry should be valid."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Future Key',
            prefix=full_key[:8],
            hashed_key=hashed,
            is_active=True,
            expires_at=timezone.now() + timedelta(days=30),
        )
        self.assertTrue(key.is_valid)

    def test_revoked_key_is_invalid(self):
        """A revoked (inactive) key should be invalid."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Revoked Key',
            prefix=full_key[:8],
            hashed_key=hashed,
            is_active=False,
        )
        self.assertFalse(key.is_valid)

    def test_expired_key_is_invalid(self):
        """An expired key should be invalid."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Expired Key',
            prefix=full_key[:8],
            hashed_key=hashed,
            is_active=True,
            expires_at=timezone.now() - timedelta(days=1),
        )
        self.assertFalse(key.is_valid)

    def test_is_expired_property(self):
        """is_expired should return True for past expiry dates."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Test',
            prefix=full_key[:8],
            hashed_key=hashed,
            expires_at=timezone.now() - timedelta(hours=1),
        )
        self.assertTrue(key.is_expired)

    def test_is_expired_none_means_not_expired(self):
        """is_expired should return False when expires_at is None."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='No Expiry',
            prefix=full_key[:8],
            hashed_key=hashed,
            expires_at=None,
        )
        self.assertFalse(key.is_expired)

    def test_record_usage_updates_timestamp(self):
        """record_usage should update last_used_at."""
        full_key, hashed = APIKey.generate_key()
        key = APIKey.objects.create(
            user=self.user,
            name='Usage Key',
            prefix=full_key[:8],
            hashed_key=hashed,
        )
        self.assertIsNone(key.last_used_at)
        key.record_usage()
        key.refresh_from_db()
        self.assertIsNotNone(key.last_used_at)
