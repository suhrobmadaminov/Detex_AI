"""
Detex — Account Signals.

Auto-create Profile and free Subscription when a new User is created.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger('apps')


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created: bool, **kwargs) -> None:
    """Auto-create a Profile when a new User is created."""
    if created:
        from .models import Profile
        Profile.objects.get_or_create(user=instance)
        logger.debug('Profile created for user: %s', instance.email)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_free_subscription(sender, instance, created: bool, **kwargs) -> None:
    """Auto-create a free Subscription when a new User is created."""
    if created:
        try:
            from apps.billing.models import Plan, Subscription
            free_plan = Plan.objects.filter(name='free').first()
            if free_plan:
                Subscription.objects.get_or_create(
                    user=instance,
                    defaults={
                        'plan': free_plan,
                        'status': 'active',
                    },
                )
                logger.debug('Free subscription created for user: %s', instance.email)
        except Exception:
            # Billing app may not be migrated yet during initial setup
            pass
