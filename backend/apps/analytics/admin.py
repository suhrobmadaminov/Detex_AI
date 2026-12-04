"""
Detex — Analytics Admin Configuration.

Admin panel for DailyMetric and MonthlyMetric models.
"""

from __future__ import annotations

from django.contrib import admin

from .models import DailyMetric, MonthlyMetric


@admin.register(DailyMetric)
class DailyMetricAdmin(admin.ModelAdmin):
    """Admin configuration for the DailyMetric model."""

    list_display = [
        'date',
        'total_scans',
        'unique_users',
        'new_users',
        'total_words_processed',
        'total_humanizations',
        'total_media_scans',
        'revenue',
        'avg_processing_time_ms',
        'ai_detection_rate',
        'error_count',
        'api_requests',
    ]
    list_filter = ['date']
    search_fields = ['date']
    readonly_fields = [
        'id', 'date', 'total_scans', 'unique_users', 'new_users',
        'total_words_processed', 'total_humanizations', 'total_media_scans',
        'revenue', 'avg_processing_time_ms', 'ai_detection_rate',
        'error_count', 'api_requests',
    ]
    ordering = ['-date']
    list_per_page = 50
    date_hierarchy = 'date'


@admin.register(MonthlyMetric)
class MonthlyMetricAdmin(admin.ModelAdmin):
    """Admin configuration for the MonthlyMetric model."""

    list_display = [
        'month',
        'total_scans',
        'unique_users',
        'new_users',
        'churned_users',
        'revenue',
        'mrr',
        'arpu',
        'total_words',
    ]
    list_filter = ['month']
    search_fields = ['month']
    readonly_fields = [
        'id', 'month', 'total_scans', 'unique_users', 'new_users',
        'churned_users', 'revenue', 'mrr', 'arpu', 'total_words',
    ]
    ordering = ['-month']
    list_per_page = 50
    date_hierarchy = 'month'
