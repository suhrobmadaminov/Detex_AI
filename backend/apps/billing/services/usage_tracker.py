"""
Detex — Usage Tracker Service.

Redis-based usage tracking with daily and monthly counters,
limit enforcement, and warning notifications at 80% usage.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from django.core.cache import caches

logger = logging.getLogger('apps')


class UsageTracker:
    """
    Track and enforce usage limits per user based on their subscription plan.

    Uses Redis counters with TTL for automatic expiration.
    """

    @staticmethod
    def _get_redis():
        """Get Redis cache backend for usage counters."""
        try:
            return caches['rate_limit']
        except Exception:
            try:
                return caches['default']
            except Exception:
                return None

    @staticmethod
    def check_limit(user, action: str) -> bool:
        """
        Check if user is within their usage limit for the given action.

        Args:
            user: User instance.
            action: Action name ('scan', 'words', 'humanize_words', 'media', 'api').

        Returns:
            True if user can perform the action, False if limit exceeded.
        """
        if getattr(user, 'is_superadmin', False):
            return True

        subscription = getattr(user, 'subscription', None)
        if not subscription:
            return False

        plan = subscription.plan
        redis = UsageTracker._get_redis()
        if not redis:
            return True  # If Redis is down, allow action

        today = date.today().isoformat()
        month = date.today().strftime('%Y-%m')

        if action == 'scan':
            daily_key = f'usage:daily:{user.id}:scan:{today}'
            daily_used = int(redis.get(daily_key) or 0)
            limit = plan.scans_per_day
            return limit == -1 or daily_used < limit

        elif action == 'words':
            monthly_key = f'usage:monthly:{user.id}:words:{month}'
            monthly_used = int(redis.get(monthly_key) or 0)
            limit = plan.words_per_month
            return limit == -1 or monthly_used < limit

        elif action == 'humanize_words':
            monthly_key = f'usage:monthly:{user.id}:humanize_words:{month}'
            monthly_used = int(redis.get(monthly_key) or 0)
            return monthly_used < plan.humanize_words_per_month

        elif action == 'media':
            monthly_key = f'usage:monthly:{user.id}:media:{month}'
            monthly_used = int(redis.get(monthly_key) or 0)
            return monthly_used < plan.media_files_per_month

        elif action == 'api':
            daily_key = f'usage:daily:{user.id}:api:{today}'
            daily_used = int(redis.get(daily_key) or 0)
            return plan.api_requests_per_day == -1 or daily_used < plan.api_requests_per_day

        return True

    @staticmethod
    def increment(user, action: str, amount: int = 1) -> None:
        """
        Increment usage counter for the given action.

        Also logs the usage event and checks if 80% warning should be sent.

        Args:
            user: User instance.
            action: Action name.
            amount: Amount to increment (e.g., word count).
        """
        if amount <= 0:
            raise ValueError(
                f'Usage increment amount must be positive, got {amount}',
            )

        redis = UsageTracker._get_redis()
        if not redis:
            return

        today = date.today().isoformat()
        month = date.today().strftime('%Y-%m')

        daily_key = f'usage:daily:{user.id}:{action}:{today}'
        monthly_key = f'usage:monthly:{user.id}:{action}:{month}'

        try:
            # Increment daily counter
            current_daily = redis.get(daily_key)
            if current_daily is None:
                redis.set(daily_key, amount, timeout=172800)  # 48h TTL
            else:
                redis.incr(daily_key, amount)

            # Increment monthly counter
            current_monthly = redis.get(monthly_key)
            if current_monthly is None:
                redis.set(monthly_key, amount, timeout=2764800)  # 32 days TTL
            else:
                redis.incr(monthly_key, amount)

            # Check 80% warning
            UsageTracker._check_warning(user, action, monthly_key, redis)

        except Exception as exc:
            logger.warning('Usage tracking failed: %s', exc)

    @staticmethod
    def _check_warning(user, action: str, monthly_key: str, redis) -> None:
        """Send warning notification when user reaches 80% of their limit."""
        try:
            subscription = getattr(user, 'subscription', None)
            if not subscription:
                return

            plan = subscription.plan
            monthly_used = int(redis.get(monthly_key) or 0)

            limit_map = {
                'words': plan.words_per_month,
                'humanize_words': plan.humanize_words_per_month,
                'media': plan.media_files_per_month,
                'scan': plan.scans_per_day * 30,  # Approximate monthly
            }

            limit = limit_map.get(action, 0)
            if limit > 0 and monthly_used >= limit * 0.8:
                warning_key = f'usage:warning_sent:{user.id}:{action}'
                if not redis.get(warning_key):
                    redis.set(warning_key, 1, timeout=86400)
                    logger.info(
                        'Usage warning 80%%: user=%s, action=%s, used=%d/%d',
                        user.email, action, monthly_used, limit,
                    )
        except Exception:
            pass

    @staticmethod
    def get_usage(user) -> dict[str, Any]:
        """
        Get current usage statistics for display in the UI.

        Returns dict with all usage counters and their limits.
        """
        redis = UsageTracker._get_redis()
        subscription = getattr(user, 'subscription', None)

        if not subscription:
            return {'error': 'No subscription found'}

        plan = subscription.plan
        today = date.today().isoformat()
        month = date.today().strftime('%Y-%m')

        def _get(key: str) -> int:
            if not redis:
                return 0
            try:
                return int(redis.get(key) or 0)
            except Exception:
                return 0

        return {
            'scans_today': _get(f'usage:daily:{user.id}:scan:{today}'),
            'scans_limit_daily': plan.scans_per_day,
            'words_this_month': _get(f'usage:monthly:{user.id}:words:{month}'),
            'words_limit_monthly': plan.words_per_month,
            'humanize_words_this_month': _get(f'usage:monthly:{user.id}:humanize_words:{month}'),
            'humanize_limit_monthly': plan.humanize_words_per_month,
            'media_this_month': _get(f'usage:monthly:{user.id}:media:{month}'),
            'media_limit_monthly': plan.media_files_per_month,
            'api_requests_today': _get(f'usage:daily:{user.id}:api:{today}'),
            'api_limit_daily': plan.api_requests_per_day,
            'plan_name': plan.display_name,
        }
