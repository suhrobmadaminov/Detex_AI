"""
Detex — Notification Views.

API endpoints for listing notifications, marking them as read,
retrieving unread counts, and managing notification preferences.
"""

from __future__ import annotations

import logging

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, extend_schema_view

from .models import Notification, NotificationPreference
from .serializers import (
    MarkReadSerializer,
    NotificationPreferenceSerializer,
    NotificationSerializer,
)
from .services.in_app_service import InAppService

logger = logging.getLogger('apps')


@extend_schema_view(
    get=extend_schema(
        summary='List notifications',
        description='List notifications for the authenticated user. Supports filtering by read status via the is_read query parameter.',
        tags=['Notifications'],
    ),
)
class NotificationListView(generics.ListAPIView):
    """
    List notifications for the authenticated user.

    Supports filtering via the ``is_read`` query parameter:
    - ``?is_read=true``  — only read notifications
    - ``?is_read=false`` — only unread notifications
    - (omitted)          — all notifications

    Results are paginated using the project default pagination class.
    """

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return notifications owned by the requesting user."""
        qs = Notification.objects.filter(user=self.request.user)
        is_read_param = self.request.query_params.get('is_read')
        if is_read_param is not None:
            is_read = is_read_param.lower() in ('true', '1', 'yes')
            qs = qs.filter(is_read=is_read)
        return qs


class MarkReadView(APIView):
    """Mark a list of specific notifications as read."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Mark notifications as read',
        description='Accept a list of notification IDs and mark them as read.',
        tags=['Notifications'],
    )
    def post(self, request: Request) -> Response:
        """Accept a list of notification IDs and mark them as read."""
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ids = serializer.validated_data['ids']
        updated = InAppService.mark_read(user=request.user, notification_ids=ids)
        return Response(
            {'detail': f'{updated} notification(s) marked as read.'},
            status=status.HTTP_200_OK,
        )


class MarkAllReadView(APIView):
    """Mark every unread notification for the authenticated user as read."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Mark all notifications as read',
        description='Mark every unread notification for the authenticated user as read.',
        tags=['Notifications'],
    )
    def post(self, request: Request) -> Response:
        """Mark all unread notifications as read."""
        updated = InAppService.mark_all_read(user=request.user)
        return Response(
            {'detail': f'{updated} notification(s) marked as read.'},
            status=status.HTTP_200_OK,
        )


class UnreadCountView(APIView):
    """Return the number of unread notifications for the authenticated user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Unread notification count',
        description='Return the number of unread notifications for the authenticated user.',
        tags=['Notifications'],
    )
    def get(self, request: Request) -> Response:
        """Return unread count as a simple JSON object."""
        count = InAppService.get_unread_count(user=request.user)
        return Response({'unread_count': count}, status=status.HTTP_200_OK)


class PreferencesView(APIView):
    """
    Retrieve or partially update the authenticated user's notification preferences.

    GET  — returns the current preferences (creates defaults if missing).
    PATCH — updates one or more preference fields.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get notification preferences',
        description='Retrieve the authenticated user\'s notification preferences. Creates defaults if none exist.',
        tags=['Notifications'],
    )
    def get(self, request: Request) -> Response:
        """Return current notification preferences."""
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(prefs)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary='Update notification preferences',
        description='Partially update the authenticated user\'s notification preferences.',
        tags=['Notifications'],
    )
    def patch(self, request: Request) -> Response:
        """Partially update notification preferences."""
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
