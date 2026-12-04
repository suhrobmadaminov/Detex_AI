"""
Detex — Notification Serializers.

Serializers for notification listing, preference management,
and bulk mark-as-read operations.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    """Read-only serializer for displaying a notification to the user."""

    type_display = serializers.CharField(
        source='get_type_display',
        read_only=True,
        help_text='Human-readable notification type label.',
    )

    class Meta:
        model = Notification
        fields = [
            'id',
            'type',
            'type_display',
            'title',
            'message',
            'is_read',
            'data',
            'link',
            'created_at',
        ]
        read_only_fields = fields


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for viewing and updating notification preferences."""

    class Meta:
        model = NotificationPreference
        fields = [
            'email_on_scan_complete',
            'email_on_usage_warning',
            'email_on_payment',
            'telegram_on_scan_complete',
            'telegram_on_usage_warning',
            'in_app_enabled',
        ]


class MarkReadSerializer(serializers.Serializer):
    """Serializer for marking specific notifications as read by their IDs."""

    ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=500,
        help_text='List of notification UUIDs to mark as read.',
    )
