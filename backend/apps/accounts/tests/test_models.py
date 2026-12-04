"""
Detex — Accounts Model Tests.

Tests for User creation, validation, managers, __str__, and Profile auto-creation.
"""

from __future__ import annotations

from django.test import TestCase

from apps.accounts.models import Profile, User


class UserModelTest(TestCase):
    """Tests for the custom User model."""

    def test_create_user_with_email(self) -> None:
        """Test creating a user with email and password."""
        user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123',
            full_name='Test User',
        )
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.full_name, 'Test User')
        self.assertTrue(user.check_password('TestPass123'))
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superadmin)
        self.assertFalse(user.is_email_verified)

    def test_create_user_normalizes_email(self) -> None:
        """Test that email is normalized on creation."""
        user = User.objects.create_user(
            email='Test@EXAMPLE.COM',
            password='TestPass123',
        )
        self.assertEqual(user.email, 'Test@example.com')

    def test_create_user_without_email_raises(self) -> None:
        """Test that creating a user without email raises ValueError."""
        with self.assertRaises(ValueError):
            User.objects.create_user(email='', password='TestPass123')

    def test_create_superuser(self) -> None:
        """Test creating a superuser."""
        user = User.objects.create_superuser(
            email='admin@example.com',
            password='AdminPass123',
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_superadmin)
        self.assertTrue(user.is_email_verified)

    def test_str_returns_full_name_or_email(self) -> None:
        """Test __str__ returns full_name if available, otherwise email."""
        user1 = User.objects.create_user(email='a@b.com', password='pass', full_name='John')
        self.assertEqual(str(user1), 'John')

        user2 = User.objects.create_user(email='c@d.com', password='pass')
        self.assertEqual(str(user2), 'c@d.com')

    def test_display_name_property(self) -> None:
        """Test display_name property returns best available name."""
        user = User.objects.create_user(email='test@example.com', password='pass')
        self.assertEqual(user.display_name, 'test')

        user.full_name = 'Test User'
        user.save()
        self.assertEqual(user.display_name, 'Test User')

    def test_user_uuid_primary_key(self) -> None:
        """Test that user ID is a UUID."""
        user = User.objects.create_user(email='uuid@test.com', password='pass')
        self.assertIsNotNone(user.id)
        self.assertEqual(len(str(user.id)), 36)  # UUID format

    def test_active_queryset(self) -> None:
        """Test the active() manager method."""
        User.objects.create_user(email='active@test.com', password='pass')
        User.objects.create_user(email='blocked@test.com', password='pass', is_blocked=True)
        User.objects.create_user(email='inactive@test.com', password='pass', is_active=False)

        active_users = User.objects.active()
        self.assertEqual(active_users.count(), 1)
        self.assertEqual(active_users.first().email, 'active@test.com')

    def test_default_language_is_english(self) -> None:
        """Test that default language is English."""
        user = User.objects.create_user(email='lang@test.com', password='pass')
        self.assertEqual(user.language, 'en')


class ProfileModelTest(TestCase):
    """Tests for the Profile model."""

    def test_profile_auto_created_on_user_creation(self) -> None:
        """Test that a Profile is auto-created when a User is created."""
        user = User.objects.create_user(email='profile@test.com', password='pass')
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_profile_str(self) -> None:
        """Test Profile __str__."""
        user = User.objects.create_user(email='p@test.com', password='pass')
        profile = Profile.objects.get(user=user)
        self.assertIn('p@test.com', str(profile))
