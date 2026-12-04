"""
Detex — Detection Models.

Core models for AI detection scans: Scan, ScanResult, and ScanBatch.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.constants import (
    CLASSIFICATION_CHOICES,
    CONFIDENCE_CHOICES,
    SCAN_STATUS_CHOICES,
    SCAN_TYPE_CHOICES,
)
from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Scan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a single AI detection scan request.

    Tracks the input text, scan type, status, and metadata.
    The actual results are stored in the related ScanResult.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='scans',
        db_index=True,
    )
    scan_type = models.CharField(
        max_length=10,
        choices=SCAN_TYPE_CHOICES,
        default='text',
        db_index=True,
    )
    status = models.CharField(
        max_length=15,
        choices=SCAN_STATUS_CHOICES,
        default='pending',
        db_index=True,
    )

    # Input content
    text = models.TextField(
        help_text='The text content to analyze.',
    )
    original_filename = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Original filename if uploaded from a file.',
    )
    source_url = models.URLField(
        blank=True,
        default='',
        help_text='Source URL if scanned from a URL.',
    )
    file = models.FileField(
        upload_to='scans/%Y/%m/',
        null=True,
        blank=True,
        help_text='Uploaded file (PDF, DOCX, TXT).',
    )

    # Metadata
    word_count = models.PositiveIntegerField(default=0)
    character_count = models.PositiveIntegerField(default=0)
    sentence_count = models.PositiveIntegerField(default=0)
    language_detected = models.CharField(
        max_length=10,
        blank=True,
        default='',
        help_text='Detected language code (en, ru, uz).',
    )
    processing_time_ms = models.PositiveIntegerField(
        default=0,
        help_text='Total processing time in milliseconds.',
    )

    # Batch reference
    batch = models.ForeignKey(
        'ScanBatch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scans',
    )

    # Error tracking
    error_message = models.TextField(
        blank=True,
        default='',
        help_text='Error message if scan failed.',
    )

    # Celery task ID for tracking
    task_id = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Celery task ID for this scan.',
    )

    class Meta:
        db_table = 'detection_scan'
        verbose_name = 'Scan'
        verbose_name_plural = 'Scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='idx_scan_user_created'),
            models.Index(fields=['status'], name='idx_scan_status',
                         condition=models.Q(status__in=['pending', 'processing'])),
            models.Index(fields=['scan_type'], name='idx_scan_type'),
        ]

    def __str__(self) -> str:
        return f'Scan {self.id} ({self.scan_type}) - {self.status}'


class ScanResult(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Stores the full detection result for a completed Scan.

    Includes overall scores, per-sentence scores, word highlights,
    and per-layer detail breakdowns.
    """

    scan = models.OneToOneField(
        Scan,
        on_delete=models.CASCADE,
        related_name='result',
    )

    # Overall scores
    ai_percentage = models.FloatField(
        default=0.0,
        help_text='Overall AI probability (0-100%).',
    )
    human_percentage = models.FloatField(
        default=0.0,
        help_text='Overall Human probability (0-100%).',
    )
    classification = models.CharField(
        max_length=20,
        choices=CLASSIFICATION_CHOICES,
        default='human',
        db_index=True,
        help_text='Document classification: human/ai/mixed/ai_paraphrased.',
    )
    confidence = models.CharField(
        max_length=10,
        choices=CONFIDENCE_CHOICES,
        default='low',
        help_text='Confidence level: high/medium/low.',
    )
    raw_score = models.FloatField(
        default=0.0,
        help_text='Raw weighted ensemble score before calibration.',
    )
    calibrated_score = models.FloatField(
        default=0.0,
        help_text='Calibrated score after output mapping.',
    )

    # Detailed results (JSON)
    sentence_scores = models.JSONField(
        default=list,
        help_text='Per-sentence AI scores with labels and layer breakdowns.',
    )
    word_highlights = models.JSONField(
        default=list,
        help_text='AI-vocabulary word highlights with probabilities.',
    )
    layer_details = models.JSONField(
        default=dict,
        help_text='Per-layer scores and metadata.',
    )

    class Meta:
        db_table = 'detection_scanresult'
        verbose_name = 'Scan Result'
        verbose_name_plural = 'Scan Results'

    def __str__(self) -> str:
        return f'Result for {self.scan_id}: {self.ai_percentage}% AI ({self.classification})'


class ScanBatch(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Groups multiple scans into a batch for bulk processing.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='scan_batches',
    )
    name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional name for the batch.',
    )
    total_scans = models.PositiveIntegerField(default=0)
    completed_scans = models.PositiveIntegerField(default=0)
    failed_scans = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=15,
        choices=SCAN_STATUS_CHOICES,
        default='pending',
    )

    class Meta:
        db_table = 'detection_scanbatch'
        verbose_name = 'Scan Batch'
        verbose_name_plural = 'Scan Batches'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'Batch {self.id} ({self.completed_scans}/{self.total_scans})'
