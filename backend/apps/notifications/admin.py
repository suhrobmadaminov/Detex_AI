"""
Detex — Notification Admin Configuration.

Admin panel for Notification and NotificationPreference models.
"""

from __future__ import annotations

from django.contrib import admin

from .models import Notification, NotificationPreference


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Admin configuration for the Notification model."""

    list_display = [
        'id_short',
        'user_email',
        'type',
        'title',
        'is_read',
        'created_at',
    ]
    list_filter = ['type', 'is_read', 'created_at']
    search_fields = ['user__email', 'title', 'message']
    readonly_fields = ['id', 'user', 'type', 'data', 'created_at', 'updated_at']
    ordering = ['-created_at']
    list_per_page = 50
    raw_id_fields = ['user']

    def id_short(self, obj: Notification) -> str:
        """Display a truncated UUID for readability."""
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj: Notification) -> str:
        """Display the notification recipient's email."""
        return obj.user.email
    user_email.short_description = 'User'


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    """Admin configuration for the NotificationPreference model."""

    list_display = [
        'user_email',
        'email_on_scan_complete',
        'email_on_usage_warning',
        'email_on_payment',
        'telegram_on_scan_complete',
        'telegram_on_usage_warning',
        'in_app_enabled',
        'updated_at',
    ]
    list_filter = [
        'email_on_scan_complete',
        'email_on_payment',
        'telegram_on_scan_complete',
        'in_app_enabled',
    ]
    search_fields = ['user__email']
    readonly_fields = ['id', 'user', 'created_at', 'updated_at']
    raw_id_fields = ['user']

    def user_email(self, obj: NotificationPreference) -> str:
        """Display the user's email."""
        return obj.user.email
    user_email.short_description = 'User'
