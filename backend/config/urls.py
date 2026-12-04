"""
Detex — Root URL Configuration.

All API endpoints are versioned under /api/v1/.
"""

from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


def health_check(request):
    """Simple health check endpoint for load balancers and monitoring."""
    return JsonResponse({'status': 'healthy', 'service': 'detex-api'})


urlpatterns = [
    # Health check
    path('api/health/', health_check, name='health-check'),

    # Django Admin
    path('admin/', admin.site.urls),

    # API v1
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/detection/', include('apps.detection.urls')),
    path('api/v1/humanizer/', include('apps.humanizer.urls')),
    path('api/v1/media/', include('apps.media_analysis.urls')),
    path('api/v1/plagiarism/', include('apps.plagiarism.urls')),
    path('api/v1/optimizer/', include('apps.optimizer.urls')),
    path('api/v1/billing/', include('apps.billing.urls')),
    path('api/v1/api-keys/', include('apps.api_keys.urls')),
    path('api/v1/reports/', include('apps.reports.urls')),
    path('api/v1/notifications/', include('apps.notifications.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),

    # OpenAPI / Swagger / ReDoc
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Prometheus metrics
    path('', include('django_prometheus.urls')),
]

# Debug toolbar in development
if settings.DEBUG:
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass

# Admin site customization
admin.site.site_header = 'Detex Administration'
admin.site.site_title = 'Detex Admin'
admin.site.index_title = 'Dashboard'
