"""
Detex — Accounts View Tests.

Tests for all auth endpoints: register, login, logout, me,
Google auth, Telegram auth, verify email, forgot/reset password.
"""

from __future__ import annotations

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationToken, PasswordResetToken, User
from core.utils import generate_random_string


class RegisterViewTest(TestCase):
    """Tests for user registration."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.url = '/api/v1/auth/register/'

    def test_register_success(self) -> None:
        """Test successful registration."""
        data = {
            'email': 'new@example.com',
            'password': 'SecurePass123',
            'password_confirm': 'SecurePass123',
            'full_name': 'New User',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'new@example.com')

    def test_register_duplicate_email(self) -> None:
        """Test registration with existing email fails."""
        User.objects.create_user(email='dup@example.com', password='pass')
        data = {
            'email': 'dup@example.com',
            'password': 'SecurePass123',
            'password_confirm': 'SecurePass123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_password_mismatch(self) -> None:
        """Test registration with mismatched passwords fails."""
        data = {
            'email': 'mismatch@example.com',
            'password': 'SecurePass123',
            'password_confirm': 'DifferentPass456',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password(self) -> None:
        """Test registration with weak password fails."""
        data = {
            'email': 'weak@example.com',
            'password': '123',
            'password_confirm': '123',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginViewTest(TestCase):
    """Tests for user login."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.url = '/api/v1/auth/login/'
        self.user = User.objects.create_user(
            email='login@example.com',
            password='TestPass123',
        )

    def test_login_success(self) -> None:
        """Test successful login returns tokens."""
        data = {'email': 'login@example.com', 'password': 'TestPass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('tokens', response.data)
        self.assertIn('access', response.data['tokens'])
        self.assertIn('refresh', response.data['tokens'])

    def test_login_wrong_password(self) -> None:
        """Test login with wrong password fails."""
        data = {'email': 'login@example.com', 'password': 'WrongPass'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_nonexistent_email(self) -> None:
        """Test login with non-existent email fails."""
        data = {'email': 'nonexistent@example.com', 'password': 'TestPass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_blocked_user(self) -> None:
        """Test login with blocked account fails."""
        self.user.is_blocked = True
        self.user.save()
        data = {'email': 'login@example.com', 'password': 'TestPass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class MeViewTest(TestCase):
    """Tests for the /me endpoint."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='me@example.com',
            password='TestPass123',
            full_name='Me User',
        )
        self.client.force_authenticate(user=self.user)

    def test_get_me(self) -> None:
        """Test getting current user profile."""
        response = self.client.get('/api/v1/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'me@example.com')
        self.assertEqual(response.data['full_name'], 'Me User')

    def test_update_me(self) -> None:
        """Test updating current user profile."""
        data = {'full_name': 'Updated Name', 'language': 'ru'}
        response = self.client.patch('/api/v1/auth/me/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['full_name'], 'Updated Name')
        self.assertEqual(response.data['language'], 'ru')

    def test_get_me_unauthenticated(self) -> None:
        """Test that unauthenticated requests are rejected."""
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/v1/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ChangePasswordViewTest(TestCase):
    """Tests for password change."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='pass@example.com',
            password='OldPass123',
        )
        self.client.force_authenticate(user=self.user)

    def test_change_password_success(self) -> None:
        """Test successful password change."""
        data = {
            'old_password': 'OldPass123',
            'new_password': 'NewSecurePass456',
            'new_password_confirm': 'NewSecurePass456',
        }
        response = self.client.put('/api/v1/auth/me/password/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify new password works
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass456'))

    def test_change_password_wrong_old(self) -> None:
        """Test password change with wrong current password fails."""
        data = {
            'old_password': 'WrongOldPass',
            'new_password': 'NewSecurePass456',
            'new_password_confirm': 'NewSecurePass456',
        }
        response = self.client.put('/api/v1/auth/me/password/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class VerifyEmailViewTest(TestCase):
    """Tests for email verification."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(email='verify@test.com', password='pass')
        self.token = generate_random_string(64)
        EmailVerificationToken.objects.create(
            user=self.user,
            token=self.token,
            expires_at=timezone.now() + timedelta(hours=24),
        )

    def test_verify_email_success(self) -> None:
        """Test successful email verification."""
        response = self.client.post(
            '/api/v1/auth/verify-email/',
            {'token': self.token},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)

    def test_verify_email_invalid_token(self) -> None:
        """Test verification with invalid token fails."""
        response = self.client.post(
            '/api/v1/auth/verify-email/',
            {'token': 'invalid-token'},
            format='json',
        )
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_400_BAD_REQUEST])


class ForgotResetPasswordViewTest(TestCase):
    """Tests for forgot and reset password flow."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(email='reset@test.com', password='OldPass123')

    def test_forgot_password_existing_email(self) -> None:
        """Test forgot password with existing email succeeds (always 200)."""
        response = self.client.post(
            '/api/v1/auth/forgot-password/',
            {'email': 'reset@test.com'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(PasswordResetToken.objects.filter(user=self.user).exists())

    def test_forgot_password_nonexistent_email(self) -> None:
        """Test forgot password with non-existent email still returns 200 (no info leak)."""
        response = self.client.post(
            '/api/v1/auth/forgot-password/',
            {'email': 'nonexistent@test.com'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reset_password_success(self) -> None:
        """Test successful password reset."""
        token = generate_random_string(64)
        PasswordResetToken.objects.create(
            user=self.user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=1),
        )

        data = {
            'token': token,
            'new_password': 'NewSecurePass789',
            'new_password_confirm': 'NewSecurePass789',
        }
        response = self.client.post(
            '/api/v1/auth/reset-password/',
            data,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass789'))
