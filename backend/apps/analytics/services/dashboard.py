"""
Detex — Dashboard Analytics Service.

Provides real-time KPIs by combining Redis counters with database
aggregates for the admin dashboard.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.utils import timezone

logger = logging.getLogger('apps')


class DashboardService:
    """
    Service for assembling real-time dashboard metrics.

    Uses Redis for live counters (active users, scan throughput) and
    falls back to database queries when Redis is unavailable.
    """

    def __init__(self) -> None:
        self._redis = self._get_redis_client()

    @staticmethod
    def _get_redis_client():
        """Obtain a Redis client from django-redis cache backend."""
        try:
            from django_redis import get_redis_connection
            return get_redis_connection('default')
        except Exception:
            logger.warning('Redis not available for dashboard metrics.')
            return None

    def get_realtime_metrics(self) -> dict[str, Any]:
        """
        Assemble all real-time KPIs into a single dict.

        Returns:
            Dict with keys: active_users_now, scans_per_minute, total_users,
            today_scans, today_revenue, system_health.
        """
        return {
            'active_users_now': self._get_active_users_now(),
            'scans_per_minute': self._get_scans_per_minute(),
            'total_users': self._get_total_users(),
            'today_scans': self._get_today_scans(),
            'today_revenue': self._get_today_revenue(),
            'system_health': self._get_system_health(),
        }

    def get_daily_chart_data(self, days: int = 30) -> list[dict[str, Any]]:
        """
        Return daily metric rows for the last N days, suitable for charting.

        Args:
            days: Number of trailing days to include (default 30).

        Returns:
            List of dicts, one per day, ordered chronologically.
        """
        from apps.analytics.models import DailyMetric

        start_date = timezone.now().date() - timedelta(days=days)
        metrics = DailyMetric.objects.filter(
            date__gte=start_date,
        ).order_by('date')

        return [
            {
                'date': m.date.isoformat(),
                'total_scans': m.total_scans,
                'unique_users': m.unique_users,
                'new_users': m.new_users,
                'revenue': str(m.revenue),
                'avg_processing_time_ms': m.avg_processing_time_ms,
                'error_count': m.error_count,
            }
            for m in metrics
        ]

    def get_kpis(self) -> dict[str, Any]:
        """
        Return a comprehensive KPI summary combining real-time and historical data.

        Returns:
            Dict with real-time metrics plus 30-day chart data.
        """
        kpis = self.get_realtime_metrics()
        kpis['chart_data'] = self.get_daily_chart_data(days=30)
        return kpis

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_active_users_now(self) -> int:
        """Return the count of currently active users from Redis."""
        if self._redis:
            try:
                count = self._redis.get('detex:active_users_count')
                if count is not None:
                    return int(count)
                # Fallback: count active session keys
                keys = self._redis.keys('detex:session:*')
                return len(keys) if keys else 0
            except Exception as exc:
                logger.warning('Redis active_users lookup failed: %s', exc)
        return 0

    def _get_scans_per_minute(self) -> float:
        """Return the current scan throughput from a Redis sliding window."""
        if self._redis:
            try:
                rate = self._redis.get('detex:scans_per_minute')
                if rate is not None:
                    return round(float(rate), 2)
            except Exception as exc:
                logger.warning('Redis scans_per_minute lookup failed: %s', exc)

        # Database fallback: scans in the last 5 minutes / 5
        try:
            from apps.detection.models import Scan
            five_min_ago = timezone.now() - timedelta(minutes=5)
            count = Scan.objects.filter(created_at__gte=five_min_ago).count()
            return round(count / 5.0, 2)
        except Exception:
            return 0.0

    @staticmethod
    def _get_total_users() -> int:
        """Return the total number of registered users."""
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            return User.objects.count()
        except Exception:
            return 0

    @staticmethod
    def _get_today_scans() -> int:
        """Return the number of scans performed today."""
        try:
            from apps.detection.models import Scan
            return Scan.objects.filter(
                created_at__date=timezone.now().date(),
            ).count()
        except Exception:
            return 0

    @staticmethod
    def _get_today_revenue() -> Decimal:
        """Return revenue earned today."""
        try:
            from django.db.models import Sum
            from apps.billing.models import Payment
            result = Payment.objects.filter(
                created_at__date=timezone.now().date(),
                status='completed',
            ).aggregate(total=Sum('amount'))
            return result['total'] or Decimal('0.00')
        except Exception:
            return Decimal('0.00')

    def _get_system_health(self) -> str:
        """
        Determine overall system health status.

        Checks Redis connectivity and recent error rates to return one of:
        'healthy', 'degraded', or 'down'.
        """
        checks_passed = 0
        total_checks = 2

        # Check 1: Redis is reachable
        if self._redis:
            try:
                self._redis.ping()
                checks_passed += 1
            except Exception:
                pass
        else:
            pass  # Redis unavailable counts as failed

        # Check 2: Error rate below threshold
        try:
            from apps.analytics.models import DailyMetric
            today = DailyMetric.objects.filter(
                date=timezone.now().date(),
            ).first()
            if today:
                total = today.total_scans or 1
                error_rate = today.error_count / total
                if error_rate < 0.05:  # less than 5% errors
                    checks_passed += 1
            else:
                checks_passed += 1  # No data yet is fine
        except Exception:
            pass

        if checks_passed == total_checks:
            return 'healthy'
        elif checks_passed > 0:
            return 'degraded'
        return 'down'
