"""
Detex — Plagiarism Models.

Models for plagiarism detection scans, match records, fact-checking scans,
and individual claim verification results.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


PLAGIARISM_SCAN_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('processing', 'Processing'),
    ('completed', 'Completed'),
    ('failed', 'Failed'),
]

MATCH_TYPE_CHOICES = [
    ('verbatim', 'Verbatim'),
    ('paraphrase', 'Paraphrase'),
]

VERIFICATION_STATUS_CHOICES = [
    ('verified', 'Verified'),
    ('partially_verified', 'Partially Verified'),
    ('unverified', 'Unverified'),
    ('contradicted', 'Contradicted'),
]


class PlagiarismScan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a single plagiarism check request.

    Stores the input text, processing status, and metadata.
    Matched sources are stored as related PlagiarismMatch records.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='plagiarism_scans',
        db_index=True,
    )
    text = models.TextField(
        help_text='The text content to check for plagiarism.',
    )
    status = models.CharField(
        max_length=15,
        choices=PLAGIARISM_SCAN_STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current processing status.',
    )
    word_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of words in the submitted text.',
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
        db_table = 'plagiarism_plagiarismscan'
        verbose_name = 'Plagiarism Scan'
        verbose_name_plural = 'Plagiarism Scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_plagscan_user_created',
            ),
            models.Index(
                fields=['status'],
                name='idx_plagscan_status',
                condition=models.Q(status__in=['pending', 'processing']),
            ),
        ]

    def __str__(self) -> str:
        return f'PlagiarismScan {str(self.id)[:8]} ({self.status})'

    @property
    def overall_similarity(self) -> float:
        """Calculate overall similarity percentage based on matched text coverage."""
        matches = self.matches.all()
        if not matches or self.word_count == 0:
            return 0.0
        total_matched_length = sum(m.position_end - m.position_start for m in matches)
        text_length = len(self.text)
        if text_length == 0:
            return 0.0
        return min(100.0, (total_matched_length / text_length) * 100)


class PlagiarismMatch(UUIDPrimaryKeyMixin):
    """
    Represents a single plagiarism match found during a scan.

    Stores the matched text fragment, source information,
    similarity score, and position within the original text.
    """

    plagiarism_scan = models.ForeignKey(
        PlagiarismScan,
        on_delete=models.CASCADE,
        related_name='matches',
    )
    matched_text = models.TextField(
        help_text='The text fragment that was matched.',
    )
    source_url = models.URLField(
        max_length=2000,
        blank=True,
        default='',
        help_text='URL of the matching source.',
    )
    source_title = models.CharField(
        max_length=500,
        blank=True,
        default='',
        help_text='Title of the matching source document.',
    )
    similarity_score = models.FloatField(
        help_text='Similarity score between 0.0 and 1.0.',
    )
    match_type = models.CharField(
        max_length=15,
        choices=MATCH_TYPE_CHOICES,
        default='verbatim',
        help_text='Type of match: verbatim or paraphrase.',
    )
    position_start = models.PositiveIntegerField(
        help_text='Character position where the match starts in the original text.',
    )
    position_end = models.PositiveIntegerField(
        help_text='Character position where the match ends in the original text.',
    )

    class Meta:
        db_table = 'plagiarism_plagiarismmatch'
        verbose_name = 'Plagiarism Match'
        verbose_name_plural = 'Plagiarism Matches'
        ordering = ['position_start']

    def __str__(self) -> str:
        return (
            f'Match ({self.match_type}) @ {self.position_start}-{self.position_end} '
            f'({self.similarity_score:.0%})'
        )


class FactCheckScan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a fact-checking request.

    Extracts claims from the input text and verifies each one
    against trusted sources. Results are stored as related
    FactCheckResult and FactClaim records.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='fact_check_scans',
        db_index=True,
    )
    text = models.TextField(
        help_text='The text content to fact-check.',
    )
    status = models.CharField(
        max_length=15,
        choices=PLAGIARISM_SCAN_STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current processing status.',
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

    class Meta:
        db_table = 'plagiarism_factcheckscan'
        verbose_name = 'Fact Check Scan'
        verbose_name_plural = 'Fact Check Scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_factcheck_user_created',
            ),
        ]

    def __str__(self) -> str:
        return f'FactCheckScan {str(self.id)[:8]} ({self.status})'


class FactCheckResult(UUIDPrimaryKeyMixin):
    """
    Stores the overall fact-check result for a completed FactCheckScan.

    Contains the aggregate accuracy score across all verified claims.
    """

    fact_check_scan = models.OneToOneField(
        FactCheckScan,
        on_delete=models.CASCADE,
        related_name='result',
    )
    overall_accuracy = models.FloatField(
        default=0.0,
        help_text='Overall factual accuracy score (0.0 to 100.0).',
    )

    class Meta:
        db_table = 'plagiarism_factcheckresult'
        verbose_name = 'Fact Check Result'
        verbose_name_plural = 'Fact Check Results'

    def __str__(self) -> str:
        return f'FactCheckResult for {str(self.fact_check_scan_id)[:8]}: {self.overall_accuracy:.1f}%'


class FactClaim(UUIDPrimaryKeyMixin):
    """
    Represents an individual factual claim extracted from text
    and its verification status.

    Each claim is checked against web sources and scored
    for accuracy with supporting evidence.
    """

    fact_check = models.ForeignKey(
        FactCheckResult,
        on_delete=models.CASCADE,
        related_name='claims',
    )
    claim_text = models.TextField(
        help_text='The factual claim extracted from the source text.',
    )
    verification_status = models.CharField(
        max_length=25,
        choices=VERIFICATION_STATUS_CHOICES,
        default='unverified',
        db_index=True,
        help_text='Verification status of this claim.',
    )
    confidence = models.FloatField(
        default=0.0,
        help_text='Confidence in the verification result (0.0 to 1.0).',
    )
    sources = models.JSONField(
        default=list,
        help_text='List of sources used for verification, each with url, title, snippet.',
    )
    explanation = models.TextField(
        blank=True,
        default='',
        help_text='Human-readable explanation of the verification result.',
    )

    class Meta:
        db_table = 'plagiarism_factclaim'
        verbose_name = 'Fact Claim'
        verbose_name_plural = 'Fact Claims'
        ordering = ['id']

    def __str__(self) -> str:
        return f'Claim ({self.verification_status}): {self.claim_text[:80]}...'
