"""
Detex — Accounts Serializer Tests.

Tests for RegisterSerializer, LoginSerializer, UserSerializer,
and ChangePasswordSerializer.
"""

from django.test import TestCase, override_settings
from rest_framework.test import APIRequestFactory

from apps.accounts.models import User
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterSerializerTests(TestCase):
    """Tests for the RegisterSerializer."""

    def test_valid_registration_data(self):
        """Valid data should pass validation and create a user."""
        data = {
            'email': 'newuser@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
            'full_name': 'Test User',
        }
        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.email, 'newuser@example.com')
        self.assertEqual(user.full_name, 'Test User')
        self.assertTrue(user.check_password('StrongPass123!'))

    def test_duplicate_email_rejected(self):
        """Registering with an existing email should fail."""
        User.objects.create_user(email='existing@example.com', password='Pass1234!')
        data = {
            'email': 'existing@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
        }
        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)

    def test_password_mismatch_rejected(self):
        """Mismatched password and password_confirm should fail."""
        data = {
            'email': 'user@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'DifferentPass456!',
        }
        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password_confirm', serializer.errors)

    def test_weak_password_rejected(self):
        """A weak password should be rejected by Django validators."""
        data = {
            'email': 'user@example.com',
            'password': '123',
            'password_confirm': '123',
        }
        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)

    def test_email_normalized_to_lowercase(self):
        """Email should be normalized to lowercase."""
        data = {
            'email': 'USER@EXAMPLE.COM',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
        }
        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.email, 'user@example.com')


class LoginSerializerTests(TestCase):
    """Tests for the LoginSerializer."""

    def setUp(self):
        """Create a test user for login tests."""
        self.user = User.objects.create_user(
            email='login@example.com',
            password='ValidPass123!',
        )

    def test_valid_login(self):
        """Valid credentials should authenticate successfully."""
        data = {'email': 'login@example.com', 'password': 'ValidPass123!'}
        serializer = LoginSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['user'], self.user)

    def test_wrong_password(self):
        """Wrong password should fail validation."""
        data = {'email': 'login@example.com', 'password': 'WrongPassword1!'}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('non_field_errors', serializer.errors)

    def test_nonexistent_user(self):
        """Login with nonexistent email should fail."""
        data = {'email': 'nobody@example.com', 'password': 'SomePass123!'}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_blocked_user_rejected(self):
        """A blocked user should not be able to log in."""
        self.user.is_blocked = True
        self.user.save(update_fields=['is_blocked'])
        data = {'email': 'login@example.com', 'password': 'ValidPass123!'}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())


class UserSerializerTests(TestCase):
    """Tests for the UserSerializer."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='profile@example.com',
            password='Pass1234!',
            full_name='Profile User',
        )

    def test_read_fields_present(self):
        """Serialized data should contain all expected read fields."""
        serializer = UserSerializer(self.user)
        data = serializer.data
        self.assertEqual(data['email'], 'profile@example.com')
        self.assertEqual(data['full_name'], 'Profile User')
        self.assertIn('id', data)
        self.assertIn('total_scans', data)
        self.assertIn('created_at', data)

    def test_plan_name_defaults_to_free(self):
        """Without an active subscription, plan_name should be 'Free'."""
        serializer = UserSerializer(self.user)
        self.assertEqual(serializer.data['plan_name'], 'Free')


class ChangePasswordSerializerTests(TestCase):
    """Tests for the ChangePasswordSerializer."""

    def setUp(self):
        """Create a test user and mock request."""
        self.user = User.objects.create_user(
            email='change@example.com',
            password='OldPass123!',
        )
        self.factory = APIRequestFactory()
        self.request = self.factory.get('/')
        self.request.user = self.user

    def test_correct_old_password(self):
        """Valid old and matching new passwords should pass validation."""
        data = {
            'old_password': 'OldPass123!',
            'new_password': 'NewPass456!@',
            'new_password_confirm': 'NewPass456!@',
        }
        serializer = ChangePasswordSerializer(
            data=data, context={'request': self.request}
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_wrong_old_password(self):
        """Incorrect old password should fail validation."""
        data = {
            'old_password': 'WrongOld999!',
            'new_password': 'NewPass456!@',
            'new_password_confirm': 'NewPass456!@',
        }
        serializer = ChangePasswordSerializer(
            data=data, context={'request': self.request}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('old_password', serializer.errors)

    def test_new_password_mismatch(self):
        """Mismatched new passwords should fail validation."""
        data = {
            'old_password': 'OldPass123!',
            'new_password': 'NewPass456!@',
            'new_password_confirm': 'Different789!@',
        }
        serializer = ChangePasswordSerializer(
            data=data, context={'request': self.request}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('new_password_confirm', serializer.errors)
