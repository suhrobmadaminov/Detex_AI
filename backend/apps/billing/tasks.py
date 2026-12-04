"""
Detex — Billing Celery Tasks.

Periodic tasks for subscription management, usage resets, and invoice generation.
"""

from __future__ import annotations

import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger('apps')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_expired_subscriptions(self) -> None:
    """
    Check for expired subscriptions and revert them to free plan.

    Runs daily via Celery Beat.
    """
    from .models import Plan, Subscription

    now = timezone.now()
    expired = Subscription.objects.filter(
        status='active',
        cancel_at_period_end=True,
        current_period_end__lt=now,
    ).exclude(plan__name='free')

    free_plan = Plan.objects.filter(name='free').first()
    if not free_plan:
        logger.error('Free plan not found in database')
        return

    count = 0
    for sub in expired:
        sub.plan = free_plan
        sub.status = 'active'
        sub.cancel_at_period_end = False
        sub.stripe_subscription_id = ''
        sub.save()
        count += 1
        logger.info('Subscription expired for user %s — reverted to free', sub.user.email)

    logger.info('Expired subscriptions processed: %d', count)


@shared_task(bind=True, max_retries=1)
def reset_monthly_usage(self) -> None:
    """
    Reset monthly usage counters on the 1st of each month.

    Note: Redis keys already have TTL, so this is mainly for logging/cleanup.
    Runs on 1st of each month via Celery Beat.
    """
    logger.info('Monthly usage counters auto-expired via Redis TTL')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_usage_warning(self, user_id: str, action: str, used: int, limit: int) -> None:
    """
    Send usage warning notification when user reaches 80% of their limit.

    Args:
        user_id: UUID of the user.
        action: Usage action name.
        used: Current usage amount.
        limit: Usage limit for the plan.
    """
    try:
        from apps.accounts.models import User
        user = User.objects.get(id=user_id)

        from django.core.mail import send_mail
        from django.conf import settings

        percentage = int((used / limit) * 100) if limit > 0 else 0

        send_mail(
            subject=f'Detex: You\'ve used {percentage}% of your {action} limit',
            message=(
                f'Hi {user.display_name},\n\n'
                f'You\'ve used {used:,} out of {limit:,} {action} this month ({percentage}%).\n\n'
                f'Upgrade your plan for higher limits:\n'
                f'{settings.FRONTEND_URL}/pricing\n\n'
                f'— The Detex Team'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        logger.info('Usage warning sent to %s: %s %d/%d', user.email, action, used, limit)

    except Exception as exc:
        logger.error('Failed to send usage warning: %s', exc)
        raise self.retry(exc=exc)
