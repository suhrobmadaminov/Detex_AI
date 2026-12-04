"""
Detex — Plagiarism Views.

API endpoints for plagiarism checking, fact-checking,
and retrieval of scan results.
"""

from __future__ import annotations

import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import HasPlagiarismAccess, IsWithinUsageLimit
from core.throttling import ScanThrottle

from .models import FactCheckResult, FactCheckScan, PlagiarismScan
from .serializers import (
    FactCheckCreateSerializer,
    FactCheckScanDetailSerializer,
    PlagiarismCheckCreateSerializer,
    PlagiarismScanDetailSerializer,
)
from .tasks import run_fact_check, run_plagiarism_check

logger = logging.getLogger('apps')


class PlagiarismCheckView(APIView):
    """Submit text for plagiarism checking."""

    permission_classes = [IsAuthenticated, HasPlagiarismAccess, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]

    @extend_schema(
        summary='Check plagiarism',
        description=(
            'Submit text for plagiarism detection. The text is checked against '
            'web sources using Elasticsearch match_phrase queries and Sentence-BERT '
            'cosine similarity for paraphrase detection. Returns scan ID for polling.'
        ),
        request=PlagiarismCheckCreateSerializer,
        responses={201: PlagiarismScanDetailSerializer},
        tags=['Plagiarism'],
    )
    def post(self, request: Request) -> Response:
        """Handle plagiarism check submission."""
        serializer = PlagiarismCheckCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        word_count = len(text.split())

        scan = PlagiarismScan.objects.create(
            user=request.user,
            text=text,
            status='pending',
            word_count=word_count,
        )

        task = run_plagiarism_check.delay(str(scan.id))
        scan.task_id = task.id
        scan.save(update_fields=['task_id'])

        # Track usage
        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'plagiarism_check')
        UsageTracker.increment(request.user, 'words', word_count)

        logger.info(
            'Plagiarism scan created: %s (user=%s, words=%d)',
            scan.id, request.user.email, word_count,
        )

        return Response(
            PlagiarismScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class PlagiarismResultView(APIView):
    """Retrieve plagiarism scan results."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get plagiarism result',
        description='Get full plagiarism scan result with matched sources.',
        responses={200: PlagiarismScanDetailSerializer},
        tags=['Plagiarism'],
    )
    def get(self, request: Request, id: str) -> Response:
        """Return plagiarism scan detail with all matches."""
        scan = get_object_or_404(
            PlagiarismScan.objects.prefetch_related('matches'),
            id=id,
        )

        if not getattr(request.user, 'is_superadmin', False) and scan.user != request.user:
            return Response(
                {'error': {'code': 'PERMISSION_DENIED', 'message': 'Access denied.'}},
                status=status.HTTP_403_FORBIDDEN,
            )

        if scan.status != 'completed':
            return Response({
                'status': scan.status,
                'message': f'Scan is {scan.status}. Results will be available when processing completes.',
                'task_id': scan.task_id,
            })

        return Response(PlagiarismScanDetailSerializer(scan).data)


class FactCheckView(APIView):
    """Submit text for fact-checking."""

    permission_classes = [IsAuthenticated, HasPlagiarismAccess, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]

    @extend_schema(
        summary='Fact-check text',
        description=(
            'Submit text for fact-checking. Claims are extracted from the text, '
            'verified against web sources, and scored for accuracy. '
            'Returns scan ID for polling.'
        ),
        request=FactCheckCreateSerializer,
        responses={201: FactCheckScanDetailSerializer},
        tags=['Fact Check'],
    )
    def post(self, request: Request) -> Response:
        """Handle fact-check submission."""
        serializer = FactCheckCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']

        scan = FactCheckScan.objects.create(
            user=request.user,
            text=text,
            status='pending',
        )

        task = run_fact_check.delay(str(scan.id))
        scan.task_id = task.id
        scan.save(update_fields=['task_id'])

        # Track usage
        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'fact_check')

        logger.info(
            'Fact-check scan created: %s (user=%s)',
            scan.id, request.user.email,
        )

        return Response(
            FactCheckScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class FactCheckResultView(APIView):
    """Retrieve fact-check scan results."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get fact-check result',
        description='Get full fact-check result with verified claims.',
        responses={200: FactCheckScanDetailSerializer},
        tags=['Fact Check'],
    )
    def get(self, request: Request, id: str) -> Response:
        """Return fact-check scan detail with all claims."""
        scan = get_object_or_404(
            FactCheckScan.objects.select_related('result').prefetch_related(
                'result__claims',
            ),
            id=id,
        )

        if not getattr(request.user, 'is_superadmin', False) and scan.user != request.user:
            return Response(
                {'error': {'code': 'PERMISSION_DENIED', 'message': 'Access denied.'}},
                status=status.HTTP_403_FORBIDDEN,
            )

        if scan.status != 'completed':
            return Response({
                'status': scan.status,
                'message': f'Scan is {scan.status}. Results will be available when processing completes.',
                'task_id': scan.task_id,
            })

        return Response(FactCheckScanDetailSerializer(scan).data)
