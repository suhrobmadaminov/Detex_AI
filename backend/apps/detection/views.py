"""
Detex — Detection Views.

API endpoints for AI detection scanning: text, file, URL, batch,
scan listing, scan detail, and full results.
"""

from __future__ import annotations

import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsActiveUser, IsOwnerOrSuperAdmin, IsWithinUsageLimit
from core.throttling import ScanThrottle

from .models import Scan, ScanResult
from .serializers import (
    ScanDetailSerializer,
    ScanFileCreateSerializer,
    ScanListSerializer,
    ScanResultSerializer,
    ScanTextCreateSerializer,
    ScanURLCreateSerializer,
)
from .tasks import run_detection_pipeline

logger = logging.getLogger('apps')


class ScanTextView(APIView):
    """Scan text for AI-generated content."""

    permission_classes = [IsAuthenticated, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]

    @extend_schema(
        summary='Scan text',
        description='Submit text for AI detection analysis. Returns scan ID for polling results.',
        request=ScanTextCreateSerializer,
        responses={201: ScanDetailSerializer},
        tags=['AI Detection'],
    )
    def post(self, request: Request) -> Response:
        serializer = ScanTextCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'auto')

        # Create scan record
        word_count = len(text.split())
        scan = Scan.objects.create(
            user=request.user,
            scan_type='text',
            status='pending',
            text=text,
            word_count=word_count,
            character_count=len(text),
        )

        # Launch async detection pipeline
        task = run_detection_pipeline.delay(str(scan.id), language)
        scan.task_id = task.id
        scan.save(update_fields=['task_id'])

        # Track usage
        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'scan')
        UsageTracker.increment(request.user, 'words', word_count)

        # Update user stats
        from django.utils import timezone
        request.user.total_scans += 1
        request.user.last_scan_at = timezone.now()
        request.user.save(update_fields=['total_scans', 'last_scan_at'])

        logger.info('Scan created: %s (user=%s, words=%d)', scan.id, request.user.email, word_count)

        return Response(
            ScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class ScanFileView(APIView):
    """Scan an uploaded file for AI-generated content."""

    permission_classes = [IsAuthenticated, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Scan file',
        description='Upload a PDF, DOCX, or TXT file for AI detection.',
        request=ScanFileCreateSerializer,
        responses={201: ScanDetailSerializer},
        tags=['AI Detection'],
    )
    def post(self, request: Request) -> Response:
        serializer = ScanFileCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        file = serializer.validated_data['file']
        language = serializer.validated_data.get('language', 'auto')

        # Validate file size (50MB max)
        max_file_size = 50 * 1024 * 1024  # 50MB
        if file.size > max_file_size:
            return Response(
                {'error': {'code': 'FILE_TOO_LARGE', 'message': f'File size exceeds {max_file_size // (1024*1024)}MB limit.'}},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

        # Extract text from file
        from .services.preprocessor import TextPreprocessor
        preprocessor = TextPreprocessor()
        try:
            text = preprocessor.extract_text_from_file(file)
        except ValueError as exc:
            return Response(
                {'error': {'code': 'UNSUPPORTED_FILE_TYPE', 'message': str(exc)}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        if not text or len(text.split()) < 10:
            return Response(
                {'error': {'code': 'TEXT_TOO_SHORT', 'message': 'Could not extract enough text from the file.'}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        word_count = len(text.split())
        scan = Scan.objects.create(
            user=request.user,
            scan_type='file',
            status='pending',
            text=text,
            word_count=word_count,
            character_count=len(text),
            original_filename=file.name,
            file=file,
        )

        task = run_detection_pipeline.delay(str(scan.id), language)
        scan.task_id = task.id
        scan.save(update_fields=['task_id'])

        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'scan')
        UsageTracker.increment(request.user, 'words', word_count)

        return Response(ScanDetailSerializer(scan).data, status=status.HTTP_201_CREATED)


class ScanURLView(APIView):
    """Scan a URL's content for AI-generated text."""

    permission_classes = [IsAuthenticated, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]

    @extend_schema(
        summary='Scan URL',
        description='Fetch and scan the text content of a URL.',
        request=ScanURLCreateSerializer,
        responses={201: ScanDetailSerializer},
        tags=['AI Detection'],
    )
    def post(self, request: Request) -> Response:
        serializer = ScanURLCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        url = serializer.validated_data['url']
        language = serializer.validated_data.get('language', 'auto')

        from .services.preprocessor import TextPreprocessor
        preprocessor = TextPreprocessor()
        try:
            text = preprocessor.fetch_url_content(url)
        except ValueError as exc:
            return Response(
                {'error': {'code': 'PROCESSING_FAILED', 'message': str(exc)}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        if not text or len(text.split()) < 10:
            return Response(
                {'error': {'code': 'TEXT_TOO_SHORT', 'message': 'Not enough text content at this URL.'}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        word_count = len(text.split())
        scan = Scan.objects.create(
            user=request.user,
            scan_type='url',
            status='pending',
            text=text,
            word_count=word_count,
            character_count=len(text),
            source_url=url,
        )

        task = run_detection_pipeline.delay(str(scan.id), language)
        scan.task_id = task.id
        scan.save(update_fields=['task_id'])

        from apps.billing.services.usage_tracker import UsageTracker
        UsageTracker.increment(request.user, 'scan')
        UsageTracker.increment(request.user, 'words', word_count)

        return Response(ScanDetailSerializer(scan).data, status=status.HTTP_201_CREATED)


class ScanListView(generics.ListAPIView):
    """List all scans for the authenticated user."""

    serializer_class = ScanListSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='List scans',
        description='Get paginated list of scans for the current user.',
        tags=['AI Detection'],
    )
    def get(self, request: Request, *args, **kwargs) -> Response:
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_superadmin', False):
            return Scan.objects.all()
        return Scan.objects.filter(user=user)


class ScanDetailView(APIView):
    """Get detailed information about a specific scan."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get scan detail',
        description='Get detailed scan information including result summary.',
        responses={200: ScanDetailSerializer},
        tags=['AI Detection'],
    )
    def get(self, request: Request, id: str) -> Response:
        scan = get_object_or_404(Scan, id=id)

        if not request.user.is_superadmin and scan.user != request.user:
            return Response(
                {'error': {'code': 'PERMISSION_DENIED', 'message': 'Access denied.'}},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(ScanDetailSerializer(scan).data)


class ScanResultView(APIView):
    """Get full detection results with sentence scores and word highlights."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get scan result',
        description='Get full detection result with sentence scores, word highlights, and layer details.',
        responses={200: ScanResultSerializer},
        tags=['AI Detection'],
    )
    def get(self, request: Request, id: str) -> Response:
        scan = get_object_or_404(Scan, id=id)

        if not request.user.is_superadmin and scan.user != request.user:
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

        try:
            result = scan.result
        except ScanResult.DoesNotExist:
            return Response(
                {'error': {'code': 'NOT_FOUND', 'message': 'Results not yet available.'}},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Cache the result
        from django.core.cache import cache
        cache_key = f'cache:scan:{id}:result'
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)

        data = ScanResultSerializer(result).data
        cache.set(cache_key, data, timeout=86400)
        return Response(data)
