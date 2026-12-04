"""
Detex — Analytics Serializers.

Serializers for the admin analytics dashboard, user growth, revenue,
detection accuracy, and data export endpoints.
"""

from __future__ import annotations

from rest_framework import serializers


class DashboardSerializer(serializers.Serializer):
    """Real-time KPIs displayed on the admin dashboard."""

    active_users_now = serializers.IntegerField(
        help_text='Users currently active (from Redis).',
    )
    scans_per_minute = serializers.FloatField(
        help_text='Current scanning throughput.',
    )
    total_users = serializers.IntegerField(
        help_text='Total registered users.',
    )
    today_scans = serializers.IntegerField(
        help_text='Scans performed today so far.',
    )
    today_revenue = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text='Revenue earned today.',
    )
    system_health = serializers.CharField(
        help_text='Overall system health status (healthy/degraded/down).',
    )


class UserAnalyticsSerializer(serializers.Serializer):
    """User growth and retention analytics over a date range."""

    date = serializers.DateField()
    total_users = serializers.IntegerField()
    new_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    churned_users = serializers.IntegerField(required=False, default=0)
    retention_rate = serializers.FloatField(
        required=False,
        help_text='Percentage of users retained from the previous period.',
    )


class RevenueAnalyticsSerializer(serializers.Serializer):
    """Revenue and subscription analytics."""

    date = serializers.DateField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    mrr = serializers.DecimalField(max_digits=12, decimal_places=2)
    arr = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        help_text='Annualised Recurring Revenue (MRR * 12).',
    )
    arpu = serializers.DecimalField(max_digits=10, decimal_places=2)
    new_subscriptions = serializers.IntegerField(required=False, default=0)
    cancellations = serializers.IntegerField(required=False, default=0)


class DetectionAnalyticsSerializer(serializers.Serializer):
    """AI detection accuracy and model performance metrics."""

    date = serializers.DateField()
    total_scans = serializers.IntegerField()
    ai_detection_rate = serializers.FloatField(
        help_text='Percentage of scans classified as AI-generated.',
    )
    false_positive_rate = serializers.FloatField(
        help_text='Estimated false-positive rate.',
    )
    recall = serializers.FloatField(
        help_text='Estimated recall (true positive rate).',
    )
    avg_processing_time_ms = serializers.IntegerField()
    error_rate = serializers.FloatField(
        help_text='Percentage of scans that errored.',
    )


class ExportSerializer(serializers.Serializer):
    """Parameters for analytics data export."""

    export_type = serializers.ChoiceField(
        choices=['users', 'scans', 'revenue'],
        help_text='Which data set to export.',
    )
    start_date = serializers.DateField(
        required=False,
        help_text='Start of the export date range (inclusive).',
    )
    end_date = serializers.DateField(
        required=False,
        help_text='End of the export date range (inclusive).',
    )
