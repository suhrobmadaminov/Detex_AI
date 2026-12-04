"""
Detex — Accounts Permissions.

Account-specific permission classes.
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Object-level permission: allows access only to the resource owner."""

    message = 'You can only access your own resources.'

    def has_object_permission(self, request, view, obj) -> bool:
        return obj.user == request.user or obj.user_id == request.user.id


class IsEmailVerified(BasePermission):
    """Requires the user's email to be verified."""

    message = 'Please verify your email address to access this feature.'

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_email_verified
        )
