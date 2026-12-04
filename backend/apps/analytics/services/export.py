"""
Detex — Analytics Export Service.

Generates CSV exports of user, scan, and revenue data for admin download.
"""

from __future__ import annotations

import csv
import io
import logging
from datetime import date, timedelta
from typing import Any

from django.http import HttpResponse
from django.utils import timezone

logger = logging.getLogger('apps')


class ExportService:
    """
    Service for exporting analytics data as CSV files.

    Each export method returns a Django HttpResponse with the appropriate
    Content-Type and Content-Disposition headers for browser download.
    """

    @staticmethod
    def export_users_csv(
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> HttpResponse:
        """
        Export user registration and activity data as CSV.

        Args:
            start_date: Start of the export range (inclusive). Defaults to 90 days ago.
            end_date: End of the export range (inclusive). Defaults to today.

        Returns:
            HttpResponse containing the CSV file.
        """
        from django.contrib.auth import get_user_model

        User = get_user_model()

        end_date = end_date or timezone.now().date()
        start_date = start_date or (end_date - timedelta(days=90))

        users = User.objects.filter(
            date_joined__date__gte=start_date,
            date_joined__date__lte=end_date,
        ).order_by('date_joined').values(
            'id', 'email', 'full_name', 'date_joined',
            'is_active', 'is_email_verified', 'last_login',
        )

        return ExportService._build_csv_response(
            filename=f'detex_users_{start_date}_{end_date}.csv',
            headers=[
                'ID', 'Email', 'Full Name', 'Date Joined',
                'Is Active', 'Email Verified', 'Last Login',
            ],
            rows=[
                [
                    str(u['id']),
                    u['email'],
                    u.get('full_name', ''),
                    str(u['date_joined']),
                    str(u['is_active']),
                    str(u.get('is_email_verified', False)),
                    str(u.get('last_login', '')),
                ]
                for u in users
            ],
        )

    @staticmethod
    def export_scans_csv(
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> HttpResponse:
        """
        Export scan data as CSV.

        Args:
            start_date: Start of the export range (inclusive). Defaults to 90 days ago.
            end_date: End of the export range (inclusive). Defaults to today.

        Returns:
            HttpResponse containing the CSV file.
        """
        from apps.analytics.models import DailyMetric

        end_date = end_date or timezone.now().date()
        start_date = start_date or (end_date - timedelta(days=90))

        metrics = DailyMetric.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by('date')

        return ExportService._build_csv_response(
            filename=f'detex_scans_{start_date}_{end_date}.csv',
            headers=[
                'Date', 'Total Scans', 'Unique Users', 'Words Processed',
                'Humanizations', 'Media Scans', 'Avg Processing Time (ms)',
                'AI Detection Rate (%)', 'Error Count',
            ],
            rows=[
                [
                    str(m.date),
                    str(m.total_scans),
                    str(m.unique_users),
                    str(m.total_words_processed),
                    str(m.total_humanizations),
                    str(m.total_media_scans),
                    str(m.avg_processing_time_ms),
                    str(m.ai_detection_rate),
                    str(m.error_count),
                ]
                for m in metrics
            ],
        )

    @staticmethod
    def export_revenue_csv(
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> HttpResponse:
        """
        Export revenue data as CSV.

        Args:
            start_date: Start of the export range (inclusive). Defaults to 90 days ago.
            end_date: End of the export range (inclusive). Defaults to today.

        Returns:
            HttpResponse containing the CSV file.
        """
        from apps.analytics.models import DailyMetric

        end_date = end_date or timezone.now().date()
        start_date = start_date or (end_date - timedelta(days=90))

        metrics = DailyMetric.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by('date')

        return ExportService._build_csv_response(
            filename=f'detex_revenue_{start_date}_{end_date}.csv',
            headers=[
                'Date', 'Revenue', 'Total Scans', 'New Users', 'Unique Users',
            ],
            rows=[
                [
                    str(m.date),
                    str(m.revenue),
                    str(m.total_scans),
                    str(m.new_users),
                    str(m.unique_users),
                ]
                for m in metrics
            ],
        )

    @staticmethod
    def _build_csv_response(
        filename: str,
        headers: list[str],
        rows: list[list[str]],
    ) -> HttpResponse:
        """
        Build a Django HttpResponse containing CSV content.

        Args:
            filename: The download filename.
            headers: List of column header strings.
            rows: List of row data (each row is a list of strings).

        Returns:
            HttpResponse with content_type text/csv.
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)

        logger.info('CSV export generated: %s (%d rows)', filename, len(rows))
        return response
