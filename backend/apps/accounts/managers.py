"""
Detex — Custom User Manager.

Provides create_user(), create_superuser(), and custom querysets
for the custom User model.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth.models import BaseUserManager
from django.db import models


class CustomUserManager(BaseUserManager):
    """Custom manager for the User model with email as the unique identifier."""

    def create_user(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> Any:
        """
        Create and return a regular user with the given email and password.

        Args:
            email: User's email address (required, used as login).
            password: User's password (hashed automatically).
            **extra_fields: Additional fields for the User model.

        Returns:
            The created User instance.

        Raises:
            ValueError: If email is not provided.
        """
        if not email:
            raise ValueError('Email address is required.')

        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_superadmin', False)

        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str,
        **extra_fields: Any,
    ) -> Any:
        """
        Create and return a superuser with full admin privileges.

        Args:
            email: Superuser's email address.
            password: Superuser's password.
            **extra_fields: Additional fields.

        Returns:
            The created superuser User instance.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_superadmin', True)
        extra_fields.setdefault('is_email_verified', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)

    def active(self) -> models.QuerySet:
        """Return only active, non-blocked users."""
        return self.get_queryset().filter(is_active=True, is_blocked=False)

    def blocked(self) -> models.QuerySet:
        """Return only blocked users."""
        return self.get_queryset().filter(is_blocked=True)

    def verified(self) -> models.QuerySet:
        """Return only email-verified users."""
        return self.get_queryset().filter(is_email_verified=True)
