"""
Detex — Analytics Celery Tasks.

Periodic tasks for aggregating daily and monthly metrics,
and refreshing any materialized views used for dashboard queries.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal

from celery import shared_task
from django.db.models import Avg, Count, F, Q, Sum
from django.utils import timezone

logger = logging.getLogger('apps')


@shared_task(
    name='analytics.aggregate_daily_metrics',
    acks_late=True,
)
def aggregate_daily_metrics() -> dict:
    """
    Aggregate metrics for the current day and upsert a DailyMetric row.

    Designed to run hourly via Celery Beat.  Each invocation recalculates
    the current day's totals so the dashboard always shows fresh data.

    Returns:
        Dict summarising the aggregated values.
    """
    from django.contrib.auth import get_user_model

    from apps.analytics.models import DailyMetric

    User = get_user_model()
    today = timezone.now().date()

    # Scan aggregates
    scan_stats = _get_scan_stats(today)

    # New users today
    new_users = User.objects.filter(
        date_joined__date=today,
    ).count()

    # Unique scanning users
    unique_users = _get_unique_scan_users(today)

    # Revenue
    revenue = _get_daily_revenue(today)

    # Humanizations
    total_humanizations = _get_humanization_count(today)

    # Media scans
    total_media_scans = _get_media_scan_count(today)

    defaults = {
        'total_scans': scan_stats.get('total_scans', 0),
        'unique_users': unique_users,
        'new_users': new_users,
        'total_words_processed': scan_stats.get('total_words', 0),
        'total_humanizations': total_humanizations,
        'total_media_scans': total_media_scans,
        'revenue': revenue,
        'avg_processing_time_ms': scan_stats.get('avg_time', 0),
        'ai_detection_rate': scan_stats.get('ai_rate', 0.0),
        'error_count': scan_stats.get('error_count', 0),
        'api_requests': scan_stats.get('api_requests', 0),
    }

    metric, created = DailyMetric.objects.update_or_create(
        date=today,
        defaults=defaults,
    )

    action = 'Created' if created else 'Updated'
    logger.info(
        '%s daily metrics for %s: scans=%d, users=%d, revenue=%s',
        action, today, defaults['total_scans'], unique_users, revenue,
    )

    return {
        'date': str(today),
        'action': action.lower(),
        **{k: str(v) if isinstance(v, Decimal) else v for k, v in defaults.items()},
    }


@shared_task(
    name='analytics.aggregate_monthly_metrics',
    acks_late=True,
)
def aggregate_monthly_metrics() -> dict:
    """
    Aggregate metrics for the previous calendar month.

    Designed to run once on the first day of each month via Celery Beat.
    Summarises DailyMetric rows for the previous month into a MonthlyMetric.

    Returns:
        Dict summarising the aggregated monthly values.
    """
    from django.contrib.auth import get_user_model

    from apps.analytics.models import DailyMetric, MonthlyMetric

    User = get_user_model()

    today = timezone.now().date()
    first_of_this_month = today.replace(day=1)
    last_month_end = first_of_this_month - timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)

    daily_agg = DailyMetric.objects.filter(
        date__gte=last_month_start,
        date__lte=last_month_end,
    ).aggregate(
        total_scans=Sum('total_scans'),
        total_words=Sum('total_words_processed'),
        new_users=Sum('new_users'),
        revenue=Sum('revenue'),
    )

    total_scans = daily_agg['total_scans'] or 0
    new_users = daily_agg['new_users'] or 0
    revenue = daily_agg['revenue'] or Decimal('0.00')
    total_words = daily_agg['total_words'] or 0

    # Unique users who scanned in the month
    unique_users = _get_unique_scan_users_range(last_month_start, last_month_end)

    # Churned users: active previous month but not this month
    churned_users = _estimate_churned_users(last_month_start, last_month_end)

    # MRR from active subscriptions at month end
    mrr = _get_mrr()

    # ARPU
    arpu = Decimal('0.00')
    if unique_users > 0:
        arpu = (revenue / unique_users).quantize(Decimal('0.01'))

    defaults = {
        'total_scans': total_scans,
        'unique_users': unique_users,
        'new_users': new_users,
        'churned_users': churned_users,
        'revenue': revenue,
        'mrr': mrr,
        'arpu': arpu,
        'total_words': total_words,
    }

    metric, created = MonthlyMetric.objects.update_or_create(
        month=last_month_start,
        defaults=defaults,
    )

    action = 'Created' if created else 'Updated'
    logger.info(
        '%s monthly metrics for %s: scans=%d, revenue=%s, mrr=%s',
        action, last_month_start.strftime('%Y-%m'), total_scans, revenue, mrr,
    )

    return {
        'month': str(last_month_start),
        'action': action.lower(),
        **{k: str(v) if isinstance(v, Decimal) else v for k, v in defaults.items()},
    }


@shared_task(
    name='analytics.refresh_materialized_views',
    acks_late=True,
)
def refresh_materialized_views() -> dict:
    """
    Refresh any database materialized views used for analytics queries.

    Executes raw SQL REFRESH MATERIALIZED VIEW commands. If no materialized
    views exist yet, this is a no-op that logs a message and returns.

    Returns:
        Dict with the list of refreshed views.
    """
    from django.db import connection

    views_to_refresh = [
        'analytics_scan_summary_mv',
        'analytics_user_activity_mv',
    ]

    refreshed = []
    for view_name in views_to_refresh:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f'REFRESH MATERIALIZED VIEW CONCURRENTLY {view_name}',
                )
            refreshed.append(view_name)
            logger.info('Refreshed materialized view: %s', view_name)
        except Exception as exc:
            logger.warning(
                'Could not refresh materialized view %s: %s',
                view_name, exc,
            )

    return {'refreshed': refreshed}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _get_scan_stats(target_date: date) -> dict:
    """Aggregate scan statistics for a given date."""
    try:
        from apps.detection.models import Scan

        qs = Scan.objects.filter(created_at__date=target_date)
        total_scans = qs.count()
        error_count = qs.filter(status='error').count()

        agg = qs.aggregate(
            total_words=Sum('word_count'),
            avg_time=Avg('processing_time_ms'),
        )

        ai_scans = 0
        try:
            from apps.detection.models import ScanResult
            ai_scans = ScanResult.objects.filter(
                scan__created_at__date=target_date,
                classification__in=['ai_generated', 'likely_ai'],
            ).count()
        except Exception:
            pass

        ai_rate = round((ai_scans / total_scans) * 100, 2) if total_scans > 0 else 0.0

        return {
            'total_scans': total_scans,
            'total_words': agg['total_words'] or 0,
            'avg_time': int(agg['avg_time'] or 0),
            'ai_rate': ai_rate,
            'error_count': error_count,
            'api_requests': total_scans,
        }
    except Exception as exc:
        logger.warning('Could not aggregate scan stats: %s', exc)
        return {
            'total_scans': 0, 'total_words': 0, 'avg_time': 0,
            'ai_rate': 0.0, 'error_count': 0, 'api_requests': 0,
        }


def _get_unique_scan_users(target_date: date) -> int:
    """Count distinct users who performed a scan on a given date."""
    try:
        from apps.detection.models import Scan
        return Scan.objects.filter(
            created_at__date=target_date,
        ).values('user').distinct().count()
    except Exception:
        return 0


def _get_unique_scan_users_range(start: date, end: date) -> int:
    """Count distinct users who performed scans in a date range."""
    try:
        from apps.detection.models import Scan
        return Scan.objects.filter(
            created_at__date__gte=start,
            created_at__date__lte=end,
        ).values('user').distinct().count()
    except Exception:
        return 0


def _get_daily_revenue(target_date: date) -> Decimal:
    """Sum revenue from payments on a given date."""
    try:
        from apps.billing.models import Payment
        result = Payment.objects.filter(
            created_at__date=target_date,
            status='completed',
        ).aggregate(total=Sum('amount'))
        return result['total'] or Decimal('0.00')
    except Exception:
        return Decimal('0.00')


def _get_humanization_count(target_date: date) -> int:
    """Count humanization operations on a given date."""
    try:
        from apps.humanizer.models import HumanizeRequest
        return HumanizeRequest.objects.filter(
            created_at__date=target_date,
        ).count()
    except Exception:
        return 0


def _get_media_scan_count(target_date: date) -> int:
    """Count media scan operations on a given date."""
    try:
        from apps.media_analysis.models import MediaScan
        return MediaScan.objects.filter(
            created_at__date=target_date,
        ).count()
    except Exception:
        return 0


def _estimate_churned_users(month_start: date, month_end: date) -> int:
    """Estimate churned users by comparing active users across months."""
    try:
        from apps.detection.models import Scan

        prev_month_end = month_start - timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)

        prev_users = set(
            Scan.objects.filter(
                created_at__date__gte=prev_month_start,
                created_at__date__lte=prev_month_end,
            ).values_list('user_id', flat=True).distinct()
        )

        current_users = set(
            Scan.objects.filter(
                created_at__date__gte=month_start,
                created_at__date__lte=month_end,
            ).values_list('user_id', flat=True).distinct()
        )

        return len(prev_users - current_users)
    except Exception:
        return 0


def _get_mrr() -> Decimal:
    """Calculate current Monthly Recurring Revenue from active subscriptions."""
    try:
        from apps.billing.models import Subscription
        result = Subscription.objects.filter(
            status='active',
        ).aggregate(total=Sum('plan__monthly_price'))
        return result['total'] or Decimal('0.00')
    except Exception:
        return Decimal('0.00')
