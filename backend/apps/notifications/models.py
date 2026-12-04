"""
Detex — Notification Models.

Models for in-app notifications and per-user notification preferences.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class NotificationType(models.TextChoices):
    """Enumeration of all notification types."""

    SCAN_COMPLETE = 'scan_complete', 'Scan Complete'
    USAGE_WARNING = 'usage_warning', 'Usage Warning'
    PAYMENT_SUCCESS = 'payment_success', 'Payment Success'
    PAYMENT_FAILED = 'payment_failed', 'Payment Failed'
    WELCOME = 'welcome', 'Welcome'
    SYSTEM = 'system', 'System'


class Notification(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    An individual notification delivered to a user.

    Stores the notification type, content, read status, optional
    structured data payload, and an optional deep-link URL.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        help_text='The user this notification belongs to.',
    )
    type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        db_index=True,
        help_text='Category of the notification.',
    )
    title = models.CharField(
        max_length=200,
        help_text='Short headline displayed to the user.',
    )
    message = models.TextField(
        help_text='Full notification body.',
    )
    is_read = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Whether the user has read this notification.',
    )
    data = models.JSONField(
        default=dict,
        blank=True,
        help_text='Arbitrary structured payload (e.g. scan_id, invoice_id).',
    )
    link = models.CharField(
        max_length=500,
        blank=True,
        default='',
        help_text='Optional deep-link URL within the application.',
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
        ]
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self) -> str:
        status = 'read' if self.is_read else 'unread'
        return f'[{self.get_type_display()}] {self.title} ({status})'

    def mark_read(self) -> None:
        """Mark this notification as read."""
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read', 'updated_at'])


class NotificationPreference(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Per-user preferences controlling which notification channels are active.

    Each boolean flag determines whether a particular event triggers
    a notification on the corresponding channel.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        help_text='The user these preferences belong to.',
    )

    # Email channel
    email_on_scan_complete = models.BooleanField(
        default=True,
        help_text='Send an email when a scan completes.',
    )
    email_on_usage_warning = models.BooleanField(
        default=True,
        help_text='Send an email when approaching a usage limit.',
    )
    email_on_payment = models.BooleanField(
        default=True,
        help_text='Send an email on payment success or failure.',
    )

    # Telegram channel
    telegram_on_scan_complete = models.BooleanField(
        default=True,
        help_text='Send a Telegram message when a scan completes.',
    )
    telegram_on_usage_warning = models.BooleanField(
        default=False,
        help_text='Send a Telegram message when approaching a usage limit.',
    )

    # In-app channel
    in_app_enabled = models.BooleanField(
        default=True,
        help_text='Show in-app notifications in the bell menu.',
    )

    class Meta:
        verbose_name = 'Notification Preference'
        verbose_name_plural = 'Notification Preferences'

    def __str__(self) -> str:
        return f'NotificationPreference(user={self.user_id})'
