"""
Detex — Media Analysis Models.

Models for video, audio, and image deepfake detection scans,
including per-frame and per-segment analysis results.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


MEDIA_TYPE_CHOICES = [
    ('video', 'Video'),
    ('audio', 'Audio'),
    ('image', 'Image'),
]

MEDIA_SCAN_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('processing', 'Processing'),
    ('completed', 'Completed'),
    ('failed', 'Failed'),
]

MEDIA_CLASSIFICATION_CHOICES = [
    ('real', 'Real'),
    ('synthetic', 'Synthetic'),
    ('uncertain', 'Uncertain'),
]

CONFIDENCE_CHOICES = [
    ('high', 'High'),
    ('medium', 'Medium'),
    ('low', 'Low'),
]


class MediaScan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a single media deepfake detection scan request.

    Tracks the uploaded media file, its type, processing status,
    and associated metadata. The detection results are stored
    in the related MediaScanResult.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='media_scans',
        db_index=True,
    )
    media_type = models.CharField(
        max_length=10,
        choices=MEDIA_TYPE_CHOICES,
        db_index=True,
        help_text='Type of media being analyzed.',
    )
    status = models.CharField(
        max_length=15,
        choices=MEDIA_SCAN_STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current processing status.',
    )
    file = models.FileField(
        upload_to='media_scans/%Y/%m/',
        help_text='Uploaded media file for analysis.',
    )
    original_filename = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Original filename of the uploaded file.',
    )
    file_size = models.PositiveBigIntegerField(
        default=0,
        help_text='File size in bytes.',
    )
    duration_seconds = models.FloatField(
        null=True,
        blank=True,
        help_text='Duration in seconds (for video/audio files).',
    )
    processing_time_ms = models.PositiveIntegerField(
        default=0,
        help_text='Total processing time in milliseconds.',
    )
    task_id = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Celery task ID for tracking.',
    )
    error_message = models.TextField(
        blank=True,
        default='',
        help_text='Error message if scan failed.',
    )

    class Meta:
        db_table = 'media_analysis_mediascan'
        verbose_name = 'Media Scan'
        verbose_name_plural = 'Media Scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_mediascan_user_created',
            ),
            models.Index(
                fields=['status'],
                name='idx_mediascan_status',
                condition=models.Q(status__in=['pending', 'processing']),
            ),
            models.Index(fields=['media_type'], name='idx_mediascan_type'),
        ]

    def __str__(self) -> str:
        return f'MediaScan {str(self.id)[:8]} ({self.media_type}) - {self.status}'


class MediaScanResult(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Stores the full detection result for a completed MediaScan.

    Contains the overall AI probability score, classification,
    and detailed analysis metadata including optional heatmap
    and transcription for audio scans.
    """

    media_scan = models.OneToOneField(
        MediaScan,
        on_delete=models.CASCADE,
        related_name='result',
    )
    ai_probability = models.FloatField(
        default=0.0,
        help_text='Overall AI/synthetic probability (0-100).',
    )
    is_synthetic = models.BooleanField(
        default=False,
        help_text='Whether the media is classified as synthetic.',
    )
    classification = models.CharField(
        max_length=20,
        choices=MEDIA_CLASSIFICATION_CHOICES,
        default='uncertain',
        db_index=True,
        help_text='Final classification: real, synthetic, or uncertain.',
    )
    confidence = models.CharField(
        max_length=10,
        choices=CONFIDENCE_CHOICES,
        default='low',
        help_text='Confidence level of the classification.',
    )
    details = models.JSONField(
        default=dict,
        help_text='Detailed analysis breakdown (model scores, metadata, etc.).',
    )
    heatmap_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text='URL to the generated manipulation heatmap image.',
    )
    transcription = models.TextField(
        blank=True,
        null=True,
        help_text='Whisper transcription of audio content.',
    )
    text_ai_score = models.FloatField(
        blank=True,
        null=True,
        help_text='AI score for the transcribed text content (0-100).',
    )

    class Meta:
        db_table = 'media_analysis_mediascanresult'
        verbose_name = 'Media Scan Result'
        verbose_name_plural = 'Media Scan Results'

    def __str__(self) -> str:
        return (
            f'Result for MediaScan {str(self.media_scan_id)[:8]}: '
            f'{self.ai_probability}% AI ({self.classification})'
        )


class VideoFrameAnalysis(UUIDPrimaryKeyMixin):
    """
    Per-frame analysis result for video scans.

    Stores the AI probability, face detection status, and detailed
    model output for each extracted video frame.
    """

    media_scan = models.ForeignKey(
        MediaScan,
        on_delete=models.CASCADE,
        related_name='frame_analyses',
    )
    frame_number = models.PositiveIntegerField(
        help_text='Sequential frame number in the extraction sequence.',
    )
    timestamp_seconds = models.FloatField(
        help_text='Timestamp of this frame in seconds from video start.',
    )
    ai_probability = models.FloatField(
        help_text='AI/synthetic probability for this frame (0-100).',
    )
    face_detected = models.BooleanField(
        default=False,
        help_text='Whether a face was detected in this frame.',
    )
    details = models.JSONField(
        default=dict,
        help_text='Per-model scores and analysis metadata for this frame.',
    )

    class Meta:
        db_table = 'media_analysis_videoframeanalysis'
        verbose_name = 'Video Frame Analysis'
        verbose_name_plural = 'Video Frame Analyses'
        ordering = ['frame_number']
        unique_together = [('media_scan', 'frame_number')]

    def __str__(self) -> str:
        return (
            f'Frame {self.frame_number} @ {self.timestamp_seconds:.2f}s '
            f'({self.ai_probability:.1f}% AI)'
        )


class AudioSegmentAnalysis(UUIDPrimaryKeyMixin):
    """
    Per-segment analysis result for audio scans.

    Stores the AI probability and detailed model output for each
    segment of an audio file.
    """

    media_scan = models.ForeignKey(
        MediaScan,
        on_delete=models.CASCADE,
        related_name='segment_analyses',
    )
    start_seconds = models.FloatField(
        help_text='Start time of this segment in seconds.',
    )
    end_seconds = models.FloatField(
        help_text='End time of this segment in seconds.',
    )
    ai_probability = models.FloatField(
        help_text='AI/synthetic probability for this segment (0-100).',
    )
    details = models.JSONField(
        default=dict,
        help_text='Per-model scores and analysis metadata for this segment.',
    )

    class Meta:
        db_table = 'media_analysis_audiosegmentanalysis'
        verbose_name = 'Audio Segment Analysis'
        verbose_name_plural = 'Audio Segment Analyses'
        ordering = ['start_seconds']

    def __str__(self) -> str:
        return (
            f'Segment {self.start_seconds:.2f}s-{self.end_seconds:.2f}s '
            f'({self.ai_probability:.1f}% AI)'
        )
