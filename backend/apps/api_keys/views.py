"""
Detex -- API Keys Views.

API views for creating, listing, revoking API keys and viewing usage stats.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.db.models import Avg, Count, Q
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from .models import APIKey, APIUsageLog
from .serializers import (
    APIKeyCreateSerializer,
    APIKeyCreatedSerializer,
    APIKeySerializer,
    APIUsageSerializer,
    APIUsageStatsSerializer,
)

logger = logging.getLogger(__name__)


class APIKeyListCreateView(APIView):
    """
    List all API keys or create a new one.

    GET  /api/v1/api-keys/        - List all keys for the authenticated user.
    POST /api/v1/api-keys/        - Create a new API key.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='List API keys',
        description='List all API keys belonging to the authenticated user, ordered by creation date.',
        tags=['API Keys'],
    )
    def get(self, request: Request) -> Response:
        """List all API keys for the authenticated user."""
        keys = APIKey.objects.filter(user=request.user).order_by('-created_at')
        serializer = APIKeySerializer(keys, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary='Create API key',
        description='Create a new API key. The full key is returned only in this response and cannot be retrieved again.',
        tags=['API Keys'],
    )
    def post(self, request: Request) -> Response:
        """
        Create a new API key.

        The full key is returned ONLY in this response.
        It cannot be retrieved again after creation.
        """
        serializer = APIKeyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Generate the key
        full_key, hashed_key = APIKey.generate_key()
        prefix = full_key[:APIKey.PREFIX_LENGTH]

        api_key = APIKey.objects.create(
            user=request.user,
            name=serializer.validated_data['name'],
            prefix=prefix,
            hashed_key=hashed_key,
            expires_at=serializer.validated_data.get('expires_at'),
        )

        response_data = {
            'id': api_key.id,
            'name': api_key.name,
            'prefix': api_key.prefix,
            'full_key': full_key,
            'is_active': api_key.is_active,
            'expires_at': api_key.expires_at,
            'created_at': api_key.created_at,
        }

        logger.info(
            'API key created: %s (prefix: %s) for user %s',
            api_key.name, api_key.prefix, request.user.id,
        )

        return Response(
            APIKeyCreatedSerializer(response_data).data,
            status=status.HTTP_201_CREATED,
        )


class APIKeyDetailView(APIView):
    """
    Retrieve details of a specific API key.

    GET /api/v1/api-keys/<uuid:id>/
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Retrieve API key',
        description='Retrieve details of a specific API key (without the full key value).',
        tags=['API Keys'],
    )
    def get(self, request: Request, id) -> Response:
        """Retrieve API key details (without the full key)."""
        api_key = get_object_or_404(
            APIKey, id=id, user=request.user,
        )
        serializer = APIKeySerializer(api_key)
        return Response(serializer.data, status=status.HTTP_200_OK)


class APIKeyRevokeView(APIView):
    """
    Revoke (soft-delete) an API key.

    DELETE /api/v1/api-keys/<uuid:id>/revoke/
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Revoke API key',
        description='Revoke an API key by deactivating it. The key record is preserved for audit purposes.',
        tags=['API Keys'],
    )
    def delete(self, request: Request, id) -> Response:
        """
        Revoke an API key by setting is_active to False.

        The key record is preserved for audit purposes.
        """
        api_key = get_object_or_404(
            APIKey, id=id, user=request.user,
        )

        if not api_key.is_active:
            return Response(
                {'detail': 'API key is already revoked.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        api_key.is_active = False
        api_key.save(update_fields=['is_active', 'updated_at'])

        logger.info(
            'API key revoked: %s (prefix: %s) for user %s',
            api_key.name, api_key.prefix, request.user.id,
        )

        return Response(
            {'detail': 'API key has been revoked.'},
            status=status.HTTP_200_OK,
        )


class APIKeyUsageView(APIView):
    """
    Retrieve usage statistics for a specific API key.

    GET /api/v1/api-keys/<uuid:id>/usage/
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='API key usage statistics',
        description='Return aggregated usage statistics and recent request logs for a specific API key.',
        tags=['API Keys'],
    )
    def get(self, request: Request, id) -> Response:
        """Return aggregated usage statistics and recent logs for an API key."""
        api_key = get_object_or_404(
            APIKey, id=id, user=request.user,
        )

        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)

        logs = APIUsageLog.objects.filter(api_key=api_key)

        # Aggregate stats
        total_requests = logs.count()
        avg_response_time = logs.aggregate(
            avg=Avg('response_time_ms'),
        )['avg'] or 0.0

        success_count = logs.filter(status_code__gte=200, status_code__lt=300).count()
        success_rate = (
            (success_count / total_requests * 100) if total_requests > 0 else 0.0
        )

        requests_today = logs.filter(created_at__gte=today_start).count()
        requests_this_week = logs.filter(created_at__gte=week_start).count()

        # Top endpoints
        top_endpoints = list(
            logs.values('endpoint', 'method')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        # Recent logs (last 50)
        recent_logs = logs.order_by('-created_at')[:50]

        stats = {
            'total_requests': total_requests,
            'avg_response_time_ms': round(avg_response_time, 2),
            'success_rate': round(success_rate, 2),
            'requests_today': requests_today,
            'requests_this_week': requests_this_week,
            'top_endpoints': top_endpoints,
            'recent_logs': recent_logs,
        }

        serializer = APIUsageStatsSerializer(stats)
        return Response(serializer.data, status=status.HTTP_200_OK)
