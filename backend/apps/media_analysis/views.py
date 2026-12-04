"""
Detex — Media Analysis Views.

API endpoints for uploading and analyzing video, audio, and image files
for deepfake detection, plus listing and detail retrieval of scan results.
"""

from __future__ import annotations

import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import HasMediaAccess, IsWithinUsageLimit
from core.throttling import ScanThrottle

from .models import MediaScan, MediaScanResult
from .serializers import (
    AudioUploadSerializer,
    ImageUploadSerializer,
    MediaScanDetailSerializer,
    MediaScanListSerializer,
    VideoUploadSerializer,
)
from .tasks import analyze_audio_task, analyze_image_task, analyze_video_task

logger = logging.getLogger('apps')


def _create_media_scan(
    request: Request,
    media_type: str,
    task_func,
) -> MediaScan:
    """
    Create a MediaScan record and dispatch the appropriate Celery task.

    Args:
        request: The DRF request containing the uploaded file.
        media_type: One of 'video', 'audio', or 'image'.
        task_func: The Celery task function to dispatch.

    Returns:
        The created MediaScan instance with task_id populated.
    """
    file = request.validated_data['file']

    scan = MediaScan.objects.create(
        user=request.user,
        media_type=media_type,
        status='pending',
        file=file,
        original_filename=file.name,
        file_size=file.size,
    )

    task = task_func.delay(str(scan.id))
    scan.task_id = task.id
    scan.save(update_fields=['task_id'])

    # Track usage
    from apps.billing.services.usage_tracker import UsageTracker
    UsageTracker.increment(request.user, 'media_scan')

    logger.info(
        'MediaScan created: %s (user=%s, type=%s, size=%d)',
        scan.id, request.user.email, media_type, file.size,
    )

    return scan


class VideoAnalyzeView(APIView):
    """Upload and analyze a video file for deepfake detection."""

    permission_classes = [IsAuthenticated, HasMediaAccess, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Analyze video',
        description=(
            'Upload a video file for deepfake detection. Extracts key frames, '
            'runs per-frame classification, and performs temporal aggregation. '
            'Returns the scan ID for polling results.'
        ),
        request=VideoUploadSerializer,
        responses={201: MediaScanDetailSerializer},
        tags=['Media Analysis'],
    )
    def post(self, request: Request) -> Response:
        """Handle video upload and launch analysis task."""
        serializer = VideoUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.validated_data = serializer.validated_data

        scan = _create_media_scan(request, 'video', analyze_video_task)
        return Response(
            MediaScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class AudioAnalyzeView(APIView):
    """Upload and analyze an audio file for deepfake detection."""

    permission_classes = [IsAuthenticated, HasMediaAccess, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Analyze audio',
        description=(
            'Upload an audio file for synthetic voice detection. Performs '
            'spectrogram analysis, wav2vec classification, and optional '
            'Whisper transcription with AI text scoring.'
        ),
        request=AudioUploadSerializer,
        responses={201: MediaScanDetailSerializer},
        tags=['Media Analysis'],
    )
    def post(self, request: Request) -> Response:
        """Handle audio upload and launch analysis task."""
        serializer = AudioUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.validated_data = serializer.validated_data

        scan = _create_media_scan(request, 'audio', analyze_audio_task)
        return Response(
            MediaScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class ImageAnalyzeView(APIView):
    """Upload and analyze an image file for deepfake detection."""

    permission_classes = [IsAuthenticated, HasMediaAccess, IsWithinUsageLimit]
    throttle_classes = [ScanThrottle]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary='Analyze image',
        description=(
            'Upload an image for deepfake/AI-generated detection. Uses ViT '
            'classification, frequency domain analysis, and EXIF metadata '
            'checks to determine authenticity.'
        ),
        request=ImageUploadSerializer,
        responses={201: MediaScanDetailSerializer},
        tags=['Media Analysis'],
    )
    def post(self, request: Request) -> Response:
        """Handle image upload and launch analysis task."""
        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.validated_data = serializer.validated_data

        scan = _create_media_scan(request, 'image', analyze_image_task)
        return Response(
            MediaScanDetailSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )


class MediaScanListView(generics.ListAPIView):
    """List all media scans for the authenticated user with pagination."""

    serializer_class = MediaScanListSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='List media scans',
        description='Get a paginated list of media scans for the current user.',
        tags=['Media Analysis'],
    )
    def get(self, request: Request, *args, **kwargs) -> Response:
        """Return paginated list of user media scans."""
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """Return scans for the authenticated user, or all scans for superadmins."""
        user = self.request.user
        qs = MediaScan.objects.select_related('result')
        if getattr(user, 'is_superadmin', False):
            return qs.all()
        return qs.filter(user=user)


class MediaScanDetailView(APIView):
    """Retrieve detailed information about a specific media scan."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get media scan detail',
        description=(
            'Get detailed scan information including results, '
            'per-frame analyses (video), and per-segment analyses (audio).'
        ),
        responses={200: MediaScanDetailSerializer},
        tags=['Media Analysis'],
    )
    def get(self, request: Request, id: str) -> Response:
        """Return full detail for a single media scan."""
        scan = get_object_or_404(
            MediaScan.objects.select_related('result').prefetch_related(
                'frame_analyses', 'segment_analyses',
            ),
            id=id,
        )

        if not getattr(request.user, 'is_superadmin', False) and scan.user != request.user:
            return Response(
                {'error': {'code': 'PERMISSION_DENIED', 'message': 'Access denied.'}},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(MediaScanDetailSerializer(scan).data)
