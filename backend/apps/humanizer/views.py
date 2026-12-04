"""
Detex — Humanizer Views.

API endpoints for text humanization, result retrieval, and history.
"""

from __future__ import annotations

import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import HasHumanizerAccess, IsWithinUsageLimit
from core.throttling import HumanizeThrottle

from .models import HumanizeRequest, HumanizeResult
from .serializers import (
    HumanizeCreateSerializer,
    HumanizeHistorySerializer,
    HumanizeResultSerializer,
)
from .tasks import run_humanize_pipeline

logger = logging.getLogger('apps')


class HumanizeTextView(APIView):
    """Submit text for AI humanization."""

    permission_classes = [IsAuthenticated, HasHumanizerAccess, IsWithinUsageLimit]
    throttle_classes = [HumanizeThrottle]

    @extend_schema(
        summary='Humanize text',
        description='Submit AI-generated text for humanization. Returns request ID for polling.',
        request=HumanizeCreateSerializer,
        tags=['Humanizer'],
    )
    def post(self, request: Request) -> Response:
        serializer = HumanizeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        word_count = len(text.split())

        humanize_req = HumanizeRequest.objects.create(
            user=request.user,
            original_text=text,
            word_count=word_count,
            language=serializer.validated_data.get('language', 'auto'),
            readability=serializer.validated_data['readability'],
            purpose=serializer.validated_data['purpose'],
            intensity=serializer.validated_data['intensity'],
            use_style_fingerprint=serializer.validated_data.get('use_style_fingerprint', False),
            status='pending',
        )

        task = run_humanize_pipeline.delay(str(humanize_req.id))
        humanize_req.task_id = task.id
        humanize_req.save(update_fields=['task_id'])

        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'humanize_words', word_count)

        request.user.total_humanizations += 1
        request.user.save(update_fields=['total_humanizations'])

        logger.info('Humanize request created: %s (user=%s, words=%d)', humanize_req.id, request.user.email, word_count)

        return Response(
            {'id': str(humanize_req.id), 'status': 'pending', 'word_count': word_count},
            status=status.HTTP_201_CREATED,
        )


class HumanizeResultView(APIView):
    """Get humanization result."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get humanize result',
        description='Get the result of a humanization request.',
        responses={200: HumanizeResultSerializer},
        tags=['Humanizer'],
    )
    def get(self, request: Request, id: str) -> Response:
        humanize_req = get_object_or_404(HumanizeRequest, id=id)

        if not request.user.is_superadmin and humanize_req.user != request.user:
            return Response({'error': {'code': 'PERMISSION_DENIED', 'message': 'Access denied.'}}, status=403)

        if humanize_req.status != 'completed':
            return Response({
                'id': str(humanize_req.id),
                'status': humanize_req.status,
                'message': f'Request is {humanize_req.status}.',
            })

        try:
            result = humanize_req.result
        except HumanizeResult.DoesNotExist:
            return Response({'error': {'code': 'NOT_FOUND', 'message': 'Result not yet available.'}}, status=404)

        return Response(HumanizeResultSerializer(result).data)


class HumanizeHistoryView(generics.ListAPIView):
    """List humanization history for the authenticated user."""

    serializer_class = HumanizeHistorySerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Humanize history',
        description='Get paginated list of humanization requests.',
        tags=['Humanizer'],
    )
    def get(self, request: Request, *args, **kwargs) -> Response:
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return HumanizeRequest.objects.filter(user=self.request.user).select_related('result')
