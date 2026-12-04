"""
Detex — Detection WebSocket Routing.

Maps WebSocket URL patterns to consumers.
"""

from django.urls import re_path

from . import consumers

websocket_urlpatterns = [
    re_path(
        r'ws/scan/(?P<scan_id>[0-9a-f-]+)/progress/$',
        consumers.ScanProgressConsumer.as_asgi(),
    ),
]
