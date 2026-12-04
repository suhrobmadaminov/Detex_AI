"""
Detex — Media Analysis Serializers.

Serializers for media scan creation (video, audio, image),
listing, detail views, and nested analysis results.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import (
    AudioSegmentAnalysis,
    MediaScan,
    MediaScanResult,
    VideoFrameAnalysis,
)


# ──────────────────────────────────────────
# Upload / Creation Serializers
# ──────────────────────────────────────────

ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'wmv', 'flv'}
ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'ogg', 'flac', 'aac', 'm4a', 'wma'}
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp', 'bmp', 'tiff', 'gif'}

MAX_VIDEO_SIZE_MB = 500
MAX_AUDIO_SIZE_MB = 100
MAX_IMAGE_SIZE_MB = 50


def _validate_media_file(
    file,
    allowed_extensions: set[str],
    max_size_mb: int,
    media_label: str,
):
    """
    Validate uploaded media file extension and size.

    Args:
        file: The uploaded file object.
        allowed_extensions: Set of allowed lowercase file extensions.
        max_size_mb: Maximum allowed file size in megabytes.
        media_label: Human-readable label for error messages (e.g. 'Video').

    Returns:
        The validated file.

    Raises:
        serializers.ValidationError: If validation fails.
    """
    ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
    if ext not in allowed_extensions:
        raise serializers.ValidationError(
            f'Unsupported {media_label.lower()} format: .{ext}. '
            f'Allowed: {", ".join(sorted(allowed_extensions))}'
        )

    max_bytes = max_size_mb * 1024 * 1024
    if file.size > max_bytes:
        size_mb = file.size / (1024 * 1024)
        raise serializers.ValidationError(
            f'{media_label} file too large ({size_mb:.1f}MB). '
            f'Maximum allowed: {max_size_mb}MB.'
        )

    return file


class VideoUploadSerializer(serializers.Serializer):
    """Serializer for uploading a video file for deepfake analysis."""

    file = serializers.FileField(
        help_text='Video file to analyze (MP4, AVI, MOV, MKV, WebM, WMV, FLV).',
    )

    def validate_file(self, value):
        """Validate video file extension and size."""
        return _validate_media_file(
            value, ALLOWED_VIDEO_EXTENSIONS, MAX_VIDEO_SIZE_MB, 'Video',
        )


class AudioUploadSerializer(serializers.Serializer):
    """Serializer for uploading an audio file for deepfake analysis."""

    file = serializers.FileField(
        help_text='Audio file to analyze (MP3, WAV, OGG, FLAC, AAC, M4A, WMA).',
    )

    def validate_file(self, value):
        """Validate audio file extension and size."""
        return _validate_media_file(
            value, ALLOWED_AUDIO_EXTENSIONS, MAX_AUDIO_SIZE_MB, 'Audio',
        )


class ImageUploadSerializer(serializers.Serializer):
    """Serializer for uploading an image file for deepfake analysis."""

    file = serializers.FileField(
        help_text='Image file to analyze (JPG, PNG, WebP, BMP, TIFF, GIF).',
    )

    def validate_file(self, value):
        """Validate image file extension and size."""
        return _validate_media_file(
            value, ALLOWED_IMAGE_EXTENSIONS, MAX_IMAGE_SIZE_MB, 'Image',
        )


# ──────────────────────────────────────────
# Result / Read Serializers
# ──────────────────────────────────────────

class VideoFrameAnalysisSerializer(serializers.ModelSerializer):
    """Serializer for per-frame video analysis results."""

    class Meta:
        model = VideoFrameAnalysis
        fields = [
            'id', 'frame_number', 'timestamp_seconds',
            'ai_probability', 'face_detected', 'details',
        ]
        read_only_fields = fields


class AudioSegmentAnalysisSerializer(serializers.ModelSerializer):
    """Serializer for per-segment audio analysis results."""

    class Meta:
        model = AudioSegmentAnalysis
        fields = [
            'id', 'start_seconds', 'end_seconds',
            'ai_probability', 'details',
        ]
        read_only_fields = fields


class MediaScanResultSerializer(serializers.ModelSerializer):
    """Full serializer for media scan results with classification details."""

    class Meta:
        model = MediaScanResult
        fields = [
            'id', 'ai_probability', 'is_synthetic',
            'classification', 'confidence', 'details',
            'heatmap_url', 'transcription', 'text_ai_score',
            'created_at',
        ]
        read_only_fields = fields


class MediaScanListSerializer(serializers.ModelSerializer):
    """Compact serializer for media scan list views."""

    result_summary = serializers.SerializerMethodField()

    class Meta:
        model = MediaScan
        fields = [
            'id', 'media_type', 'status', 'original_filename',
            'file_size', 'duration_seconds', 'processing_time_ms',
            'result_summary', 'created_at',
        ]
        read_only_fields = fields

    def get_result_summary(self, obj: MediaScan) -> dict | None:
        """Return a compact summary of the scan result if available."""
        result = getattr(obj, 'result', None)
        if not result:
            try:
                result = obj.result
            except MediaScanResult.DoesNotExist:
                return None
        return {
            'ai_probability': result.ai_probability,
            'is_synthetic': result.is_synthetic,
            'classification': result.classification,
            'confidence': result.confidence,
        }


class MediaScanDetailSerializer(serializers.ModelSerializer):
    """Full detail serializer for a media scan including result and frame/segment analyses."""

    result = MediaScanResultSerializer(read_only=True)
    frame_analyses = serializers.SerializerMethodField()
    segment_analyses = serializers.SerializerMethodField()

    class Meta:
        model = MediaScan
        fields = [
            'id', 'media_type', 'status', 'original_filename',
            'file_size', 'duration_seconds', 'processing_time_ms',
            'task_id', 'error_message',
            'result', 'frame_analyses', 'segment_analyses',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields

    def get_frame_analyses(self, obj: MediaScan) -> list[dict] | None:
        """Return per-frame analyses for video scans."""
        if obj.media_type != 'video':
            return None
        frames = obj.frame_analyses.all()[:100]
        return VideoFrameAnalysisSerializer(frames, many=True).data

    def get_segment_analyses(self, obj: MediaScan) -> list[dict] | None:
        """Return per-segment analyses for audio scans."""
        if obj.media_type != 'audio':
            return None
        segments = obj.segment_analyses.all()
        return AudioSegmentAnalysisSerializer(segments, many=True).data
