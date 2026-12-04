"""
Detex — API Keys View Tests.

Tests for list, create, and revoke API key endpoints.
"""

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.api_keys.models import APIKey


class APIKeyListCreateViewTests(TestCase):
    """Tests for the APIKeyListCreateView endpoint."""

    def setUp(self):
        """Create test user and client."""
        self.client = APIClient()
        self.url = '/api/v1/api-keys/'
        self.user = User.objects.create_user(
            email='apikeys@example.com',
            password='Pass1234!',
        )

    def test_list_requires_auth(self):
        """Listing API keys should require authentication."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_own_keys(self):
        """User should see only their own API keys."""
        full_key, hashed = APIKey.generate_key()
        APIKey.objects.create(
            user=self.user,
            name='My Key',
            prefix=full_key[:8],
            hashed_key=hashed,
        )

        other_user = User.objects.create_user(
            email='other_keys@example.com',
            password='Pass1234!',
        )
        other_key, other_hash = APIKey.generate_key()
        APIKey.objects.create(
            user=other_user,
            name='Other Key',
            prefix=other_key[:8],
            hashed_key=other_hash,
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'My Key')

    def test_create_key(self):
        """Creating a new API key should return the full key once."""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'name': 'New Key'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('full_key', response.data)
        self.assertTrue(response.data['full_key'].startswith('dtx_'))
        self.assertEqual(response.data['name'], 'New Key')

    def test_create_requires_auth(self):
        """Creating an API key should require authentication."""
        response = self.client.post(
            self.url,
            {'name': 'Unauthorized Key'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class APIKeyRevokeViewTests(TestCase):
    """Tests for the APIKeyRevokeView endpoint."""

    def setUp(self):
        """Create test user and API key."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='revoke@example.com',
            password='Pass1234!',
        )
        full_key, hashed = APIKey.generate_key()
        self.api_key = APIKey.objects.create(
            user=self.user,
            name='Revocable Key',
            prefix=full_key[:8],
            hashed_key=hashed,
            is_active=True,
        )
        self.url = f'/api/v1/api-keys/{self.api_key.id}/revoke/'

    def test_revoke_key(self):
        """Revoking an active key should set is_active to False."""
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.api_key.refresh_from_db()
        self.assertFalse(self.api_key.is_active)

    def test_revoke_already_revoked_returns_400(self):
        """Revoking an already revoked key should return 400."""
        self.api_key.is_active = False
        self.api_key.save(update_fields=['is_active'])
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_revoke_requires_auth(self):
        """Revoking should require authentication."""
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cannot_revoke_other_users_key(self):
        """User should not be able to revoke another user's key."""
        other_user = User.objects.create_user(
            email='other_revoke@example.com',
            password='Pass1234!',
        )
        self.client.force_authenticate(user=other_user)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
