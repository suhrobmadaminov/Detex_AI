"""
Detex — Humanizer Models.

Models for AI text humanization requests and results,
including self-detection loop tracking.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.constants import INTENSITY_CHOICES, PURPOSE_CHOICES, READABILITY_CHOICES
from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class HumanizeRequest(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a text humanization request.

    Tracks the original text, settings, and processing status.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='humanize_requests',
        db_index=True,
    )
    original_text = models.TextField(
        help_text='Original AI-generated text to humanize.',
    )
    language = models.CharField(max_length=10, default='auto')
    readability = models.CharField(
        max_length=20,
        choices=READABILITY_CHOICES,
        default='university',
    )
    purpose = models.CharField(
        max_length=20,
        choices=PURPOSE_CHOICES,
        default='general',
    )
    intensity = models.CharField(
        max_length=10,
        choices=INTENSITY_CHOICES,
        default='balanced',
    )
    use_style_fingerprint = models.BooleanField(
        default=False,
        help_text='Whether to use the user\'s style fingerprint.',
    )

    # Metadata
    word_count = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=15,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending',
        db_index=True,
    )
    processing_time_ms = models.PositiveIntegerField(default=0)
    task_id = models.CharField(max_length=255, blank=True, default='')
    error_message = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'humanizer_request'
        ordering = ['-created_at']
        verbose_name = 'Humanize Request'
        verbose_name_plural = 'Humanize Requests'

    def __str__(self) -> str:
        return f'Humanize {self.id} ({self.status})'


class HumanizeResult(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Stores the humanized text output and quality metrics.

    Tracks self-detection iterations and meaning preservation.
    """

    request = models.OneToOneField(
        HumanizeRequest,
        on_delete=models.CASCADE,
        related_name='result',
    )
    humanized_text = models.TextField(
        help_text='The humanized version of the original text.',
    )

    # Quality metrics
    meaning_preservation = models.FloatField(
        default=0.0,
        help_text='Cosine similarity between original and humanized (0-1).',
    )
    ai_score_before = models.FloatField(
        default=0.0,
        help_text='AI detection score of original text (0-100).',
    )
    ai_score_after = models.FloatField(
        default=0.0,
        help_text='AI detection score of humanized text (0-100).',
    )
    grammar_score = models.FloatField(
        default=0.0,
        help_text='Grammar correctness score (0-1).',
    )
    fluency_score = models.FloatField(
        default=0.0,
        help_text='Fluency/naturalness score (0-1).',
    )

    # Self-detection loop
    iterations_count = models.PositiveIntegerField(
        default=1,
        help_text='Number of humanize-detect iterations performed.',
    )
    iteration_details = models.JSONField(
        default=list,
        help_text='Details of each iteration: [{ai_score, text_preview, ...}]',
    )

    # Word counts
    original_word_count = models.PositiveIntegerField(default=0)
    humanized_word_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'humanizer_result'
        verbose_name = 'Humanize Result'
        verbose_name_plural = 'Humanize Results'

    def __str__(self) -> str:
        return f'Result for {self.request_id}: {self.ai_score_before}% → {self.ai_score_after}%'
