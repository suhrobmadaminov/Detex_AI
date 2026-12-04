"""
Detex -- API Keys Serializers.

DRF serializers for API key creation, listing, and usage statistics.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import APIKey, APIUsageLog


class APIKeyCreateSerializer(serializers.Serializer):
    """
    Serializer for creating a new API key.

    Only accepts a name. The key itself is auto-generated.
    """

    name = serializers.CharField(
        max_length=255,
        help_text='A descriptive name for this API key.',
    )
    expires_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
        default=None,
        help_text='Optional expiration date. Leave empty for no expiry.',
    )


class APIKeySerializer(serializers.ModelSerializer):
    """
    Serializer for listing API keys.

    Shows prefix and metadata but NEVER the full key.
    """

    class Meta:
        model = APIKey
        fields = [
            'id', 'name', 'prefix', 'is_active',
            'last_used_at', 'expires_at', 'created_at',
        ]
        read_only_fields = fields


class APIKeyCreatedSerializer(serializers.Serializer):
    """
    Serializer for the API key creation response.

    Shows the full key ONCE at creation time. This is the only
    time the full key is available.
    """

    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    prefix = serializers.CharField(read_only=True)
    full_key = serializers.CharField(
        read_only=True,
        help_text='The full API key. Store this securely -- it will not be shown again.',
    )
    is_active = serializers.BooleanField(read_only=True)
    expires_at = serializers.DateTimeField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)


class APIUsageSerializer(serializers.ModelSerializer):
    """Serializer for API usage log entries."""

    class Meta:
        model = APIUsageLog
        fields = [
            'id', 'endpoint', 'method', 'status_code',
            'response_time_ms', 'ip_address', 'created_at',
        ]
        read_only_fields = fields


class APIUsageStatsSerializer(serializers.Serializer):
    """Serializer for aggregated API usage statistics."""

    total_requests = serializers.IntegerField(read_only=True)
    avg_response_time_ms = serializers.FloatField(read_only=True)
    success_rate = serializers.FloatField(
        read_only=True,
        help_text='Percentage of 2xx responses.',
    )
    requests_today = serializers.IntegerField(read_only=True)
    requests_this_week = serializers.IntegerField(read_only=True)
    top_endpoints = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
    )
    recent_logs = APIUsageSerializer(many=True, read_only=True)
