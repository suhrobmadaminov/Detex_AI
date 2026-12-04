"""
Detex — Detection WebSocket Consumer.

Provides real-time scan progress updates via WebSocket.
Clients connect to ws/scan/<scan_id>/progress/?token=<jwt_token>
and receive layer completion events and final results.
"""

from __future__ import annotations

import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger('apps')


class ScanProgressConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time scan progress tracking.

    Events sent to client:
    - layer_complete: {layer, score, time_ms, progress}
    - scan_complete: {result: {...full ScanResult JSON...}}
    - scan_error: {error: "message"}
    """

    async def connect(self) -> None:
        """Authenticate and join the scan-specific channel group."""
        # Extract JWT token from query string
        query_string = self.scope.get('query_string', b'').decode()
        token = None
        for param in query_string.split('&'):
            if param.startswith('token='):
                token = param.split('=', 1)[1]
                break

        if not token:
            await self.close(code=4001)
            return

        user = await self._authenticate_token(token)
        if not user:
            await self.close(code=4001)
            return

        self.user = user
        self.scan_id = self.scope['url_route']['kwargs']['scan_id']
        self.room_group = f'scan_{self.scan_id}'

        # Verify the user owns this scan
        owns_scan = await self._verify_scan_ownership(self.scan_id, user.id)
        if not owns_scan:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

        logger.debug('WebSocket connected: scan=%s, user=%s', self.scan_id, user.email)

    async def disconnect(self, close_code: int) -> None:
        """Leave the channel group on disconnect."""
        if hasattr(self, 'room_group'):
            await self.channel_layer.group_discard(self.room_group, self.channel_name)

    async def scan_progress(self, event: dict) -> None:
        """Forward progress event from Celery task to the WebSocket client."""
        await self.send(text_data=json.dumps(event['data']))

    @database_sync_to_async
    def _authenticate_token(self, token: str):
        """Validate JWT token and return user."""
        try:
            from rest_framework_simplejwt.tokens import AccessToken
            validated = AccessToken(token)
            from django.contrib.auth import get_user_model
            User = get_user_model()
            return User.objects.get(id=validated['user_id'])
        except Exception:
            return None

    @database_sync_to_async
    def _verify_scan_ownership(self, scan_id: str, user_id) -> bool:
        """Verify the user owns the scan or is superadmin."""
        from .models import Scan
        try:
            scan = Scan.objects.get(id=scan_id)
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.get(id=user_id)
            return scan.user_id == user_id or getattr(user, 'is_superadmin', False)
        except Exception:
            return False
