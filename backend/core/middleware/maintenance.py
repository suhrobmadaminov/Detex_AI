"""
Detex — Maintenance Mode Middleware.

When MAINTENANCE_MODE is enabled, returns a 503 JSON response
for all API requests. Admin and health check endpoints are excluded.
"""

from __future__ import annotations

from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse


class MaintenanceModeMiddleware:
    """Returns 503 for all API requests when maintenance mode is active."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not getattr(settings, 'MAINTENANCE_MODE', False):
            return self.get_response(request)

        # Allow admin, health check, and static files
        path = request.path
        if path.startswith(('/admin/', '/api/health/', '/static/', '/media/')):
            return self.get_response(request)

        return JsonResponse(
            {
                'error': {
                    'code': 'MAINTENANCE',
                    'message': (
                        'Detex is currently undergoing scheduled maintenance. '
                        'We will be back shortly. Thank you for your patience.'
                    ),
                    'details': {},
                }
            },
            status=503,
        )
