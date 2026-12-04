"""
Detex — Authentication Backends.

Custom backends for email/username login, Google OAuth, and Telegram Login.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from django.http import HttpRequest

User = get_user_model()


class EmailOrUsernameBackend(ModelBackend):
    """
    Authenticate using either email or username with password.

    This is the primary authentication backend for Detex.
    """

    def authenticate(
        self,
        request: HttpRequest | None = None,
        email: str | None = None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> Any | None:
        if password is None:
            return None

        identifier = email or username or kwargs.get('email')
        if not identifier:
            return None

        try:
            user = User.objects.get(
                Q(email__iexact=identifier) | Q(username__iexact=identifier)
            )
        except User.DoesNotExist:
            User().set_password(password)  # Constant-time comparison
            return None
        except User.MultipleObjectsReturned:
            user = User.objects.filter(email__iexact=identifier).first()
            if user is None:
                return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None


class GoogleOAuthBackend(ModelBackend):
    """Authenticate users via Google OAuth subject ID."""

    def authenticate(
        self,
        request: HttpRequest | None = None,
        google_id: str | None = None,
        **kwargs: Any,
    ) -> Any | None:
        if not google_id:
            return None
        try:
            user = User.objects.get(google_id=google_id)
            if self.user_can_authenticate(user):
                return user
        except User.DoesNotExist:
            pass
        return None


class TelegramAuthBackend(ModelBackend):
    """Authenticate users via Telegram user ID."""

    def authenticate(
        self,
        request: HttpRequest | None = None,
        telegram_id: int | None = None,
        **kwargs: Any,
    ) -> Any | None:
        if not telegram_id:
            return None
        try:
            user = User.objects.get(telegram_id=telegram_id)
            if self.user_can_authenticate(user):
                return user
        except User.DoesNotExist:
            pass
        return None
