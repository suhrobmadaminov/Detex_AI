"""
Detex — Permission Classes.

Custom DRF permissions for role-based and plan-based access control.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.utils import timezone
from rest_framework.permissions import BasePermission

if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.views import APIView


class IsSuperAdmin(BasePermission):
    """Only allows access to Superadmin users (is_superadmin=True)."""

    message = 'Superadmin access required.'

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, 'is_superadmin', False)
        )


class IsActiveUser(BasePermission):
    """Allows access to any active, non-blocked, email-verified user."""

    message = 'Your account must be active and verified.'

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if not user.is_active:
            self.message = 'Your account has been deactivated.'
            return False
        if getattr(user, 'is_blocked', False):
            self.message = 'Your account has been blocked. Contact support.'
            return False
        if not getattr(user, 'is_email_verified', False):
            self.message = 'Please verify your email address.'
            return False
        return True


class HasActivePlan(BasePermission):
    """Allows access to users with an active paid subscription."""

    message = 'An active paid subscription is required. Upgrade at /pricing.'

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user.is_authenticated:
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        subscription = getattr(request.user, 'subscription', None)
        if not subscription:
            return False
        if subscription.status != 'active' or subscription.plan.name == 'free':
            return False
        # Check if subscription has expired even if status is still 'active'
        end_date = getattr(subscription, 'current_period_end', None)
        if end_date and end_date < timezone.now():
            self.message = 'Your subscription has expired. Please renew at /pricing.'
            return False
        return True


class HasFeatureAccess(BasePermission):
    """
    Base permission that checks access to a specific feature based on the user's plan.

    Subclass and set `feature_name` to the feature slug.
    """

    feature_name: str | None = None
    message = 'Your current plan does not include this feature. Please upgrade.'

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user.is_authenticated:
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        subscription = getattr(request.user, 'subscription', None)
        if not subscription or subscription.status != 'active':
            return False
        # Check if subscription has expired even if status is still 'active'
        end_date = getattr(subscription, 'current_period_end', None)
        if end_date and end_date < timezone.now():
            self.message = 'Your subscription has expired. Please renew at /pricing.'
            return False
        return getattr(subscription.plan, f'has_{self.feature_name}', False)


class HasHumanizerAccess(HasFeatureAccess):
    """Checks that the user's plan includes humanizer access."""
    feature_name = 'humanizer'
    message = 'Humanizer is available on Pro, Team, and Enterprise plans.'


class HasMediaAccess(HasFeatureAccess):
    """Checks that the user's plan includes media analysis access."""
    feature_name = 'media_analysis'
    message = 'Media analysis is available on Pro, Team, and Enterprise plans.'


class HasPlagiarismAccess(HasFeatureAccess):
    """Checks that the user's plan includes plagiarism checker access."""
    feature_name = 'plagiarism'
    message = 'Plagiarism checker is available on Pro, Team, Education, and Enterprise plans.'


class HasAPIAccess(HasFeatureAccess):
    """Checks that the user's plan includes API access."""
    feature_name = 'api_access'
    message = 'API access is available on Pro, Team, Education, and Enterprise plans.'


class IsOwnerOrSuperAdmin(BasePermission):
    """Object-level permission: allows access only to the owner or superadmin."""

    message = 'You can only access your own resources.'

    def has_object_permission(self, request: Request, view: APIView, obj: object) -> bool:
        if getattr(request.user, 'is_superadmin', False):
            return True
        return getattr(obj, 'user', None) == request.user or getattr(obj, 'user_id', None) == request.user.id


class IsWithinUsageLimit(BasePermission):
    """Checks that the user has not exceeded their usage limit for the given action."""

    message = 'You have exceeded your usage limit. Please upgrade your plan.'

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user.is_authenticated:
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        from apps.billing.services.usage_tracker import UsageTracker
        return UsageTracker.check_limit(request.user, action='scan')
