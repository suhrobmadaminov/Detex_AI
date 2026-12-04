"""
Detex — Notification Celery Tasks.

Async tasks for dispatching notifications across email, Telegram,
and in-app channels, respecting user preferences.
"""

from __future__ import annotations

import logging
from typing import Any

from celery import shared_task

logger = logging.getLogger('apps')


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    acks_late=True,
    name='notifications.send_email_notification',
)
def send_email_notification(
    self,
    user_id: str,
    notification_type: str,
    subject: str,
    template_context: dict[str, Any],
) -> None:
    """
    Send an email notification to a user.

    Checks user preferences before dispatching. Retries up to 3 times
    on transient failures.

    Args:
        user_id: UUID of the target user.
        notification_type: One of the NotificationType values.
        subject: Email subject line.
        template_context: Dict of context variables for the email template.
    """
    from django.contrib.auth import get_user_model

    from .models import NotificationPreference

    User = get_user_model()

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning('send_email_notification: user %s not found, skipping.', user_id)
        return

    # Check preferences
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    should_send = _check_email_preference(prefs, notification_type)
    if not should_send:
        logger.info(
            'send_email_notification: user %s has disabled email for %s.',
            user_id, notification_type,
        )
        return

    try:
        from .services.email_service import EmailService

        email_service = EmailService()
        email_service.send_generic(
            to_email=user.email,
            subject=subject,
            template_context=template_context,
        )
        logger.info(
            'Email notification sent to %s (type=%s).',
            user.email, notification_type,
        )
    except Exception as exc:
        logger.error(
            'Email notification failed for %s: %s',
            user.email, exc,
        )
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=15,
    acks_late=True,
    name='notifications.send_telegram_notification',
)
def send_telegram_notification(
    self,
    telegram_id: str,
    notification_type: str,
    message: str,
    user_id: str | None = None,
) -> None:
    """
    Send a Telegram notification via the Bot API.

    Checks user preferences (if user_id provided) before dispatching.
    Retries up to 3 times on transient failures.

    Args:
        telegram_id: Telegram chat ID of the recipient.
        notification_type: One of the NotificationType values.
        message: Formatted message text (supports Telegram HTML).
        user_id: Optional user UUID for preference checking.
    """
    if user_id:
        from django.contrib.auth import get_user_model

        from .models import NotificationPreference

        User = get_user_model()
        try:
            user = User.objects.get(id=user_id)
            prefs, _ = NotificationPreference.objects.get_or_create(user=user)
            if not _check_telegram_preference(prefs, notification_type):
                logger.info(
                    'send_telegram_notification: user %s disabled telegram for %s.',
                    user_id, notification_type,
                )
                return
        except User.DoesNotExist:
            logger.warning(
                'send_telegram_notification: user %s not found, sending anyway.',
                user_id,
            )

    try:
        from .services.telegram_service import TelegramNotificationService

        service = TelegramNotificationService()
        service.send_message(telegram_id=telegram_id, text=message)
        logger.info(
            'Telegram notification sent to %s (type=%s).',
            telegram_id, notification_type,
        )
    except Exception as exc:
        logger.error(
            'Telegram notification failed for %s: %s',
            telegram_id, exc,
        )
        raise self.retry(exc=exc)


@shared_task(
    name='notifications.create_in_app_notification',
)
def create_in_app_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    data: dict[str, Any] | None = None,
    link: str = '',
) -> str | None:
    """
    Create an in-app notification for a user.

    Checks that in-app notifications are enabled in user preferences
    before creating the record.

    Args:
        user_id: UUID of the target user.
        notification_type: One of the NotificationType values.
        title: Notification headline.
        message: Notification body.
        data: Optional structured payload.
        link: Optional deep-link URL.

    Returns:
        The notification UUID as a string, or None if skipped.
    """
    from django.contrib.auth import get_user_model

    from .models import NotificationPreference
    from .services.in_app_service import InAppService

    User = get_user_model()

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning('create_in_app_notification: user %s not found.', user_id)
        return None

    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    if not prefs.in_app_enabled:
        logger.info(
            'create_in_app_notification: user %s has in-app disabled.',
            user_id,
        )
        return None

    notification = InAppService.create_notification(
        user=user,
        notification_type=notification_type,
        title=title,
        message=message,
        data=data or {},
        link=link,
    )
    return str(notification.id)


def _check_email_preference(prefs: Any, notification_type: str) -> bool:
    """Return True if the user has enabled email for the given notification type."""
    mapping = {
        'scan_complete': prefs.email_on_scan_complete,
        'usage_warning': prefs.email_on_usage_warning,
        'payment_success': prefs.email_on_payment,
        'payment_failed': prefs.email_on_payment,
    }
    return mapping.get(notification_type, True)


def _check_telegram_preference(prefs: Any, notification_type: str) -> bool:
    """Return True if the user has enabled Telegram for the given notification type."""
    mapping = {
        'scan_complete': prefs.telegram_on_scan_complete,
        'usage_warning': prefs.telegram_on_usage_warning,
    }
    return mapping.get(notification_type, False)
