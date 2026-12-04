"""
Detex — Analytics Models.

Aggregated metric models for daily and monthly business intelligence.
"""

from __future__ import annotations

from django.db import models

from core.mixins import UUIDPrimaryKeyMixin


class DailyMetric(UUIDPrimaryKeyMixin):
    """
    Pre-aggregated metrics for a single calendar day.

    Populated by a periodic Celery task that runs hourly and upserts
    the current day's row.  Historical rows are immutable after the day ends.
    """

    date = models.DateField(
        unique=True,
        db_index=True,
        help_text='The calendar date these metrics represent.',
    )
    total_scans = models.IntegerField(
        default=0,
        help_text='Total number of scans performed on this day.',
    )
    unique_users = models.IntegerField(
        default=0,
        help_text='Number of distinct users who performed at least one scan.',
    )
    new_users = models.IntegerField(
        default=0,
        help_text='Number of new user registrations on this day.',
    )
    total_words_processed = models.BigIntegerField(
        default=0,
        help_text='Cumulative word count across all scans.',
    )
    total_humanizations = models.IntegerField(
        default=0,
        help_text='Number of humanization operations performed.',
    )
    total_media_scans = models.IntegerField(
        default=0,
        help_text='Number of media (image/document) scans performed.',
    )
    revenue = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Total revenue earned on this day (in base currency).',
    )
    avg_processing_time_ms = models.IntegerField(
        default=0,
        help_text='Average scan processing time in milliseconds.',
    )
    ai_detection_rate = models.FloatField(
        default=0.0,
        help_text='Percentage of scans classified as AI-generated.',
    )
    error_count = models.IntegerField(
        default=0,
        help_text='Number of failed or errored scans.',
    )
    api_requests = models.IntegerField(
        default=0,
        help_text='Total API requests received (all endpoints).',
    )

    class Meta:
        ordering = ['-date']
        verbose_name = 'Daily Metric'
        verbose_name_plural = 'Daily Metrics'

    def __str__(self) -> str:
        return f'DailyMetric({self.date})'


class MonthlyMetric(UUIDPrimaryKeyMixin):
    """
    Pre-aggregated metrics for a single calendar month.

    Populated by a periodic Celery task that runs on the first day of
    each month, summarising the previous month's data.
    """

    month = models.DateField(
        unique=True,
        help_text='First day of the month these metrics represent (YYYY-MM-01).',
    )
    total_scans = models.IntegerField(
        default=0,
        help_text='Total scans performed during the month.',
    )
    unique_users = models.IntegerField(
        default=0,
        help_text='Distinct active users during the month.',
    )
    new_users = models.IntegerField(
        default=0,
        help_text='New user registrations during the month.',
    )
    churned_users = models.IntegerField(
        default=0,
        help_text='Users who cancelled or did not renew during the month.',
    )
    revenue = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        help_text='Total revenue for the month.',
    )
    mrr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Monthly Recurring Revenue at end of month.',
    )
    arpu = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Average Revenue Per User.',
    )
    total_words = models.BigIntegerField(
        default=0,
        help_text='Cumulative words processed during the month.',
    )

    class Meta:
        ordering = ['-month']
        verbose_name = 'Monthly Metric'
        verbose_name_plural = 'Monthly Metrics'

    def __str__(self) -> str:
        return f'MonthlyMetric({self.month.strftime("%Y-%m")})'
