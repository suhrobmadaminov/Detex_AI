"""
Detex — Analytics Views.

Admin-only API endpoints for the analytics dashboard, user growth,
revenue trends, detection accuracy, and CSV data export.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from core.permissions import IsSuperAdmin

from .models import DailyMetric, MonthlyMetric
from .serializers import (
    DashboardSerializer,
    DetectionAnalyticsSerializer,
    ExportSerializer,
    RevenueAnalyticsSerializer,
    UserAnalyticsSerializer,
)
from .services.dashboard import DashboardService
from .services.export import ExportService

logger = logging.getLogger('apps')


class DashboardView(APIView):
    """
    Real-time KPI dashboard for superadmins.

    Returns active users, scan throughput, total users, today's scans,
    today's revenue, and overall system health status.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='Dashboard KPIs',
        description='Return real-time dashboard KPIs including active users, scan throughput, revenue, and system health.',
        tags=['Analytics'],
    )
    def get(self, request: Request) -> Response:
        """Return real-time dashboard KPIs."""
        service = DashboardService()
        metrics = service.get_realtime_metrics()
        serializer = DashboardSerializer(metrics)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserAnalyticsView(APIView):
    """
    User growth, retention, and churn analytics.

    Accepts optional ``start_date`` and ``end_date`` query parameters
    (ISO format).  Defaults to the last 30 days.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='User analytics',
        description='Return user growth, retention, and churn data points over the requested date range. Defaults to the last 30 days.',
        tags=['Analytics'],
    )
    def get(self, request: Request) -> Response:
        """Return user growth data points over the requested date range."""
        end_date = self._parse_date(request, 'end_date', timezone.now().date())
        start_date = self._parse_date(request, 'start_date', end_date - timedelta(days=30))

        daily_metrics = DailyMetric.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by('date')

        data = []
        cumulative_users = self._get_cumulative_users_before(start_date)

        for metric in daily_metrics:
            cumulative_users += metric.new_users
            data.append({
                'date': metric.date,
                'total_users': cumulative_users,
                'new_users': metric.new_users,
                'active_users': metric.unique_users,
                'churned_users': 0,
                'retention_rate': 0.0,
            })

        # Enrich with churn data from monthly metrics
        monthly = {
            m.month.replace(day=1): m
            for m in MonthlyMetric.objects.filter(
                month__gte=start_date.replace(day=1),
                month__lte=end_date,
            )
        }
        for point in data:
            month_key = point['date'].replace(day=1)
            if month_key in monthly:
                mm = monthly[month_key]
                point['churned_users'] = mm.churned_users
                if mm.unique_users > 0:
                    point['retention_rate'] = round(
                        ((mm.unique_users - mm.churned_users) / mm.unique_users) * 100, 2,
                    )

        serializer = UserAnalyticsSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @staticmethod
    def _parse_date(request: Request, param: str, default):
        """Parse a date query param or return the default."""
        from datetime import date as date_type

        value = request.query_params.get(param)
        if value:
            try:
                return date_type.fromisoformat(value)
            except (ValueError, TypeError):
                pass
        return default

    @staticmethod
    def _get_cumulative_users_before(date) -> int:
        """Sum new_users from all daily metrics before the given date."""
        from django.db.models import Sum

        result = DailyMetric.objects.filter(date__lt=date).aggregate(
            total=Sum('new_users'),
        )
        return result['total'] or 0


class RevenueAnalyticsView(APIView):
    """
    Revenue, MRR, ARR, and ARPU trends.

    Accepts optional ``start_date`` and ``end_date`` query parameters.
    Defaults to the last 30 days.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='Revenue analytics',
        description='Return revenue, MRR, ARR, and ARPU trend data over the requested date range. Defaults to the last 30 days.',
        tags=['Analytics'],
    )
    def get(self, request: Request) -> Response:
        """Return revenue data points over the requested date range."""
        end_date = UserAnalyticsView._parse_date(request, 'end_date', timezone.now().date())
        start_date = UserAnalyticsView._parse_date(
            request, 'start_date', end_date - timedelta(days=30),
        )

        daily_metrics = DailyMetric.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by('date')

        # Get the latest monthly metric for MRR/ARPU context
        latest_monthly = MonthlyMetric.objects.order_by('-month').first()
        mrr = latest_monthly.mrr if latest_monthly else 0
        arpu = latest_monthly.arpu if latest_monthly else 0

        # Compute daily subscription events from the billing models
        from apps.billing.models import Payment, Subscription
        from django.db.models import Count, Q
        from django.db.models.functions import TruncDate

        # New subscriptions per day
        new_subs_by_date = dict(
            Subscription.objects.filter(
                created_at__date__gte=start_date,
                created_at__date__lte=end_date,
            ).annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(count=Count('id'))
            .values_list('day', 'count')
        )

        # Cancellations per day
        cancellations_by_date = dict(
            Subscription.objects.filter(
                canceled_at__date__gte=start_date,
                canceled_at__date__lte=end_date,
            ).annotate(day=TruncDate('canceled_at'))
            .values('day')
            .annotate(count=Count('id'))
            .values_list('day', 'count')
        )

        data = []
        for metric in daily_metrics:
            data.append({
                'date': metric.date,
                'revenue': metric.revenue,
                'mrr': mrr,
                'arr': mrr * 12,
                'arpu': arpu,
                'new_subscriptions': new_subs_by_date.get(metric.date, 0),
                'cancellations': cancellations_by_date.get(metric.date, 0),
            })

        serializer = RevenueAnalyticsSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DetectionAnalyticsView(APIView):
    """
    AI detection accuracy, false-positive rate, recall, and model performance.

    Accepts optional ``start_date`` and ``end_date`` query parameters.
    Defaults to the last 30 days.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='Detection analytics',
        description='Return AI detection accuracy, false-positive rate, recall, and model performance data over the requested date range.',
        tags=['Analytics'],
    )
    def get(self, request: Request) -> Response:
        """Return detection accuracy data points."""
        end_date = UserAnalyticsView._parse_date(request, 'end_date', timezone.now().date())
        start_date = UserAnalyticsView._parse_date(
            request, 'start_date', end_date - timedelta(days=30),
        )

        daily_metrics = DailyMetric.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by('date')

        data = []
        for metric in daily_metrics:
            total = metric.total_scans or 1
            error_rate = round((metric.error_count / total) * 100, 2)

            # Compute false positive rate from user feedback (flagged scans)
            false_positive_rate = round(
                getattr(metric, 'false_positive_count', 0) / total * 100, 2,
            )
            # Compute recall from confirmed AI detections vs total AI scans
            confirmed_ai = getattr(metric, 'confirmed_ai_count', 0)
            total_ai = max(1, getattr(metric, 'total_ai_detected', total))
            recall = round(confirmed_ai / total_ai * 100, 2) if confirmed_ai > 0 else None

            data.append({
                'date': metric.date,
                'total_scans': metric.total_scans,
                'ai_detection_rate': metric.ai_detection_rate,
                'false_positive_rate': false_positive_rate,
                'recall': recall,
                'avg_processing_time_ms': metric.avg_processing_time_ms,
                'error_rate': error_rate,
            })

        serializer = DetectionAnalyticsSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ExportView(APIView):
    """
    Export analytics data as a CSV file.

    Accepts ``export_type`` as a query parameter (users, scans, revenue).
    Optionally accepts ``start_date`` and ``end_date``.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        summary='Export analytics CSV',
        description='Export analytics data as a CSV file. Supports export types: users, scans, and revenue, with optional date range filtering.',
        tags=['Analytics'],
    )
    def get(self, request: Request) -> Response:
        """Validate export parameters and return a CSV HttpResponse."""
        serializer = ExportSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        export_type = serializer.validated_data['export_type']
        start_date = serializer.validated_data.get('start_date')
        end_date = serializer.validated_data.get('end_date')

        export_service = ExportService()

        if export_type == 'users':
            return export_service.export_users_csv(
                start_date=start_date, end_date=end_date,
            )
        elif export_type == 'scans':
            return export_service.export_scans_csv(
                start_date=start_date, end_date=end_date,
            )
        elif export_type == 'revenue':
            return export_service.export_revenue_csv(
                start_date=start_date, end_date=end_date,
            )

        return Response(
            {'detail': 'Invalid export type.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
