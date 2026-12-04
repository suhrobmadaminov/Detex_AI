"""
Detex — Accounts Permission Tests.

Tests for IsSuperAdmin, IsActiveUser, and IsOwner permission classes.
"""

from django.test import TestCase
from rest_framework.test import APIRequestFactory

from apps.accounts.models import User
from apps.accounts.permissions import IsOwner
from core.permissions import IsActiveUser, IsSuperAdmin


class IsSuperAdminTests(TestCase):
    """Tests for the IsSuperAdmin permission class."""

    def setUp(self):
        """Create test users and request factory."""
        self.factory = APIRequestFactory()
        self.permission = IsSuperAdmin()
        self.superadmin = User.objects.create_user(
            email='admin@example.com',
            password='Pass1234!',
            is_superadmin=True,
        )
        self.regular_user = User.objects.create_user(
            email='regular@example.com',
            password='Pass1234!',
        )

    def test_superadmin_passes(self):
        """Superadmin user should be granted permission."""
        request = self.factory.get('/')
        request.user = self.superadmin
        self.assertTrue(self.permission.has_permission(request, None))

    def test_regular_user_fails(self):
        """Regular user should be denied permission."""
        request = self.factory.get('/')
        request.user = self.regular_user
        self.assertFalse(self.permission.has_permission(request, None))

    def test_anonymous_user_fails(self):
        """Anonymous user should be denied permission."""
        from django.contrib.auth.models import AnonymousUser
        request = self.factory.get('/')
        request.user = AnonymousUser()
        self.assertFalse(self.permission.has_permission(request, None))


class IsActiveUserTests(TestCase):
    """Tests for the IsActiveUser permission class."""

    def setUp(self):
        """Create test users and request factory."""
        self.factory = APIRequestFactory()
        self.permission = IsActiveUser()

    def test_active_verified_user_passes(self):
        """Active, non-blocked, email-verified user should pass."""
        user = User.objects.create_user(
            email='active@example.com',
            password='Pass1234!',
            is_email_verified=True,
        )
        request = self.factory.get('/')
        request.user = user
        self.assertTrue(self.permission.has_permission(request, None))

    def test_blocked_user_fails(self):
        """Blocked user should be denied."""
        user = User.objects.create_user(
            email='blocked@example.com',
            password='Pass1234!',
            is_blocked=True,
            is_email_verified=True,
        )
        request = self.factory.get('/')
        request.user = user
        self.assertFalse(self.permission.has_permission(request, None))

    def test_unverified_user_fails(self):
        """User with unverified email should be denied."""
        user = User.objects.create_user(
            email='unverified@example.com',
            password='Pass1234!',
            is_email_verified=False,
        )
        request = self.factory.get('/')
        request.user = user
        self.assertFalse(self.permission.has_permission(request, None))

    def test_inactive_user_fails(self):
        """Inactive user should be denied."""
        user = User.objects.create_user(
            email='inactive@example.com',
            password='Pass1234!',
            is_active=False,
            is_email_verified=True,
        )
        request = self.factory.get('/')
        request.user = user
        self.assertFalse(self.permission.has_permission(request, None))


class IsOwnerTests(TestCase):
    """Tests for the IsOwner permission class."""

    def setUp(self):
        """Create test users and request factory."""
        self.factory = APIRequestFactory()
        self.permission = IsOwner()
        self.owner = User.objects.create_user(
            email='owner@example.com',
            password='Pass1234!',
        )
        self.other_user = User.objects.create_user(
            email='other@example.com',
            password='Pass1234!',
        )

    def test_owner_passes(self):
        """Owner of the object should be granted access."""

        class MockObj:
            def __init__(self, user):
                self.user = user
                self.user_id = user.id

        obj = MockObj(self.owner)
        request = self.factory.get('/')
        request.user = self.owner
        self.assertTrue(self.permission.has_object_permission(request, None, obj))

    def test_non_owner_fails(self):
        """Non-owner should be denied access."""

        class MockObj:
            def __init__(self, user):
                self.user = user
                self.user_id = user.id

        obj = MockObj(self.owner)
        request = self.factory.get('/')
        request.user = self.other_user
        self.assertFalse(self.permission.has_object_permission(request, None, obj))
