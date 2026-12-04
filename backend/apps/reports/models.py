"""
Detex -- Reports Models.

Models for PDF/HTML report generation, shareable links, and authenticity certificates.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Report(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a generated report for a detection scan.

    Reports can be in PDF or HTML format and are stored in cloud storage.
    """

    FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('html', 'HTML'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('generating', 'Generating'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    scan = models.ForeignKey(
        'detection.Scan',
        on_delete=models.CASCADE,
        related_name='reports',
        db_index=True,
        help_text='The detection scan this report is based on.',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports',
        db_index=True,
        help_text='The user who requested this report.',
    )
    file = models.FileField(
        upload_to='reports/%Y/%m/',
        null=True,
        blank=True,
        help_text='Generated report file.',
    )
    format = models.CharField(
        max_length=4,
        choices=FORMAT_CHOICES,
        default='pdf',
        help_text='Report output format.',
    )
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current generation status.',
    )
    generated_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp when the report was fully generated.',
    )

    class Meta:
        db_table = 'reports_report'
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_report_user_created',
            ),
            models.Index(
                fields=['scan', 'format'],
                name='idx_report_scan_format',
            ),
        ]

    def __str__(self) -> str:
        return f'Report {self.id} ({self.format}) - {self.status}'


class ShareableLink(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a shareable link for a report.

    Links are identified by a unique hash and can be time-limited
    with view counting.
    """

    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name='shareable_links',
        help_text='The report this link provides access to.',
    )
    hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text='Unique hash for the shareable URL.',
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Optional expiration timestamp. Null means no expiry.',
    )
    view_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of times this link has been accessed.',
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this shareable link is currently active.',
    )

    class Meta:
        db_table = 'reports_shareable_link'
        verbose_name = 'Shareable Link'
        verbose_name_plural = 'Shareable Links'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'ShareableLink {self.hash[:12]}... for Report {self.report_id}'

    @property
    def is_expired(self) -> bool:
        """Check whether this link has expired."""
        from django.utils import timezone
        if self.expires_at is None:
            return False
        return timezone.now() >= self.expires_at

    @property
    def is_valid(self) -> bool:
        """Check whether this link is both active and not expired."""
        return self.is_active and not self.is_expired

    def increment_views(self) -> None:
        """Increment the view counter."""
        self.view_count += 1
        self.save(update_fields=['view_count'])


class Certificate(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents an authenticity certificate for a detection scan.

    Certificates prove that a text has been analyzed and provide
    confidence scores for style matching, AI detection, and plagiarism.
    Each certificate has a unique hash and QR code for verification.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='certificates',
        db_index=True,
        help_text='The user who owns this certificate.',
    )
    scan = models.ForeignKey(
        'detection.Scan',
        on_delete=models.CASCADE,
        related_name='certificates',
        help_text='The detection scan this certificate is for.',
    )
    hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text='Unique verification hash for this certificate.',
    )
    style_match_score = models.FloatField(
        default=0.0,
        help_text='Writing style match score (0-100).',
    )
    ai_score = models.FloatField(
        default=0.0,
        help_text='AI detection score (0-100).',
    )
    plagiarism_score = models.FloatField(
        default=0.0,
        help_text='Plagiarism detection score (0-100).',
    )
    authorship_confidence = models.FloatField(
        default=0.0,
        help_text='Authorship confidence score (0-100).',
    )
    qr_code_url = models.URLField(
        blank=True,
        default='',
        help_text='URL to the QR code image for verification.',
    )
    pdf_url = models.URLField(
        blank=True,
        default='',
        help_text='URL to the certificate PDF.',
    )

    class Meta:
        db_table = 'reports_certificate'
        verbose_name = 'Certificate'
        verbose_name_plural = 'Certificates'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_cert_user_created',
            ),
        ]

    def __str__(self) -> str:
        return f'Certificate {self.hash[:12]}... (confidence: {self.authorship_confidence}%)'
