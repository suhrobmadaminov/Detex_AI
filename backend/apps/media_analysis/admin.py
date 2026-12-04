"""
Detex — Media Analysis Admin Configuration.

Admin panel for MediaScan, MediaScanResult, VideoFrameAnalysis,
and AudioSegmentAnalysis models.
"""

from __future__ import annotations

from django.contrib import admin

from .models import (
    AudioSegmentAnalysis,
    MediaScan,
    MediaScanResult,
    VideoFrameAnalysis,
)


class MediaScanResultInline(admin.StackedInline):
    """Inline admin for MediaScanResult within MediaScanAdmin."""

    model = MediaScanResult
    can_delete = False
    readonly_fields = [
        'ai_probability', 'is_synthetic', 'classification',
        'confidence', 'details', 'heatmap_url',
        'transcription', 'text_ai_score',
    ]
    extra = 0


class VideoFrameAnalysisInline(admin.TabularInline):
    """Inline admin for VideoFrameAnalysis within MediaScanAdmin."""

    model = VideoFrameAnalysis
    can_delete = False
    readonly_fields = [
        'frame_number', 'timestamp_seconds',
        'ai_probability', 'face_detected',
    ]
    extra = 0
    max_num = 20
    ordering = ['frame_number']


class AudioSegmentAnalysisInline(admin.TabularInline):
    """Inline admin for AudioSegmentAnalysis within MediaScanAdmin."""

    model = AudioSegmentAnalysis
    can_delete = False
    readonly_fields = [
        'start_seconds', 'end_seconds', 'ai_probability',
    ]
    extra = 0
    max_num = 20
    ordering = ['start_seconds']


@admin.register(MediaScan)
class MediaScanAdmin(admin.ModelAdmin):
    """Admin configuration for MediaScan model."""

    list_display = [
        'id_short', 'user_email', 'media_type', 'status',
        'classification_display', 'ai_score_display',
        'original_filename', 'file_size_display',
        'duration_seconds', 'processing_time_ms', 'created_at',
    ]
    list_filter = ['media_type', 'status', 'created_at']
    search_fields = ['user__email', 'original_filename', 'task_id']
    readonly_fields = [
        'id', 'user', 'task_id', 'file_size',
        'processing_time_ms', 'created_at', 'updated_at',
    ]
    ordering = ['-created_at']
    list_per_page = 50
    raw_id_fields = ['user']
    inlines = [
        MediaScanResultInline,
        VideoFrameAnalysisInline,
        AudioSegmentAnalysisInline,
    ]

    def id_short(self, obj: MediaScan) -> str:
        """Display truncated UUID for readability."""
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj: MediaScan) -> str:
        """Display the user's email address."""
        return obj.user.email
    user_email.short_description = 'User'

    def classification_display(self, obj: MediaScan) -> str:
        """Display the classification from the related result."""
        try:
            result = obj.result
            return result.classification
        except MediaScanResult.DoesNotExist:
            return '\u2014'
    classification_display.short_description = 'Classification'

    def ai_score_display(self, obj: MediaScan) -> str:
        """Display the AI probability from the related result."""
        try:
            result = obj.result
            return f'{result.ai_probability:.1f}%'
        except MediaScanResult.DoesNotExist:
            return '\u2014'
    ai_score_display.short_description = 'AI %'

    def file_size_display(self, obj: MediaScan) -> str:
        """Display human-readable file size."""
        if obj.file_size < 1024:
            return f'{obj.file_size} B'
        elif obj.file_size < 1024 * 1024:
            return f'{obj.file_size / 1024:.1f} KB'
        else:
            return f'{obj.file_size / (1024 * 1024):.1f} MB'
    file_size_display.short_description = 'Size'


@admin.register(MediaScanResult)
class MediaScanResultAdmin(admin.ModelAdmin):
    """Admin configuration for MediaScanResult model."""

    list_display = [
        'media_scan', 'ai_probability', 'is_synthetic',
        'classification', 'confidence', 'created_at',
    ]
    list_filter = ['classification', 'confidence', 'is_synthetic']
    readonly_fields = [
        'media_scan', 'ai_probability', 'is_synthetic',
        'classification', 'confidence', 'details',
        'heatmap_url', 'transcription', 'text_ai_score',
    ]
    raw_id_fields = ['media_scan']


@admin.register(VideoFrameAnalysis)
class VideoFrameAnalysisAdmin(admin.ModelAdmin):
    """Admin configuration for VideoFrameAnalysis model."""

    list_display = [
        'media_scan', 'frame_number', 'timestamp_seconds',
        'ai_probability', 'face_detected',
    ]
    list_filter = ['face_detected']
    search_fields = ['media_scan__id']
    readonly_fields = [
        'media_scan', 'frame_number', 'timestamp_seconds',
        'ai_probability', 'face_detected', 'details',
    ]
    raw_id_fields = ['media_scan']
    ordering = ['media_scan', 'frame_number']


@admin.register(AudioSegmentAnalysis)
class AudioSegmentAnalysisAdmin(admin.ModelAdmin):
    """Admin configuration for AudioSegmentAnalysis model."""

    list_display = [
        'media_scan', 'start_seconds', 'end_seconds', 'ai_probability',
    ]
    search_fields = ['media_scan__id']
    readonly_fields = [
        'media_scan', 'start_seconds', 'end_seconds',
        'ai_probability', 'details',
    ]
    raw_id_fields = ['media_scan']
    ordering = ['media_scan', 'start_seconds']
