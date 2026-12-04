"""
Detex — Custom Throttling Classes.

Plan-based throttling that adjusts rate limits based on the user's subscription.
"""

from __future__ import annotations

from rest_framework.throttling import UserRateThrottle


class PlanBasedThrottle(UserRateThrottle):
    """
    Base throttle that adjusts rate based on the user's subscription plan.

    Subclass and set `action` to the throttled action name.
    """

    action: str = 'default'
    scope = 'user'

    # Default rates per plan (requests per period)
    PLAN_RATES: dict[str, str] = {
        'free': '30/minute',
        'pro': '120/minute',
        'team': '300/minute',
        'education': '120/minute',
        'enterprise': '600/minute',
    }

    def get_rate(self) -> str:
        if not self.request or not self.request.user or not self.request.user.is_authenticated:
            return '30/minute'

        if getattr(self.request.user, 'is_superadmin', False):
            return '1000/minute'

        subscription = getattr(self.request.user, 'subscription', None)
        if subscription and subscription.status == 'active':
            plan_name = subscription.plan.name
            return self.PLAN_RATES.get(plan_name, '30/minute')

        return '30/minute'

    def allow_request(self, request, view) -> bool:
        self.request = request
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)


class ScanThrottle(PlanBasedThrottle):
    """Throttle for AI detection scan endpoints."""
    scope = 'scan'
    action = 'scan'
    PLAN_RATES = {
        'free': '5/minute',
        'pro': '30/minute',
        'team': '60/minute',
        'education': '30/minute',
        'enterprise': '120/minute',
    }


class HumanizeThrottle(PlanBasedThrottle):
    """Throttle for humanizer endpoints."""
    scope = 'humanize'
    action = 'humanize'
    PLAN_RATES = {
        'free': '0/minute',
        'pro': '10/minute',
        'team': '30/minute',
        'education': '10/minute',
        'enterprise': '60/minute',
    }
