"""
Detex -- Optimizer Models.

Models for text optimization scans: readability, grammar, SEO, and GEO analysis.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class OptimizationScan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a single text optimization scan request.

    Tracks the input text, scan type (readability, grammar, SEO, GEO),
    processing status, and metadata.
    """

    SCAN_TYPE_CHOICES = [
        ('readability', 'Readability'),
        ('grammar', 'Grammar'),
        ('seo', 'SEO'),
        ('geo', 'GEO'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='optimization_scans',
        db_index=True,
        help_text='The user who initiated this scan.',
    )
    text = models.TextField(
        help_text='The text content to analyze.',
    )
    scan_type = models.CharField(
        max_length=15,
        choices=SCAN_TYPE_CHOICES,
        db_index=True,
        help_text='Type of optimization scan.',
    )
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current processing status.',
    )
    language = models.CharField(
        max_length=10,
        blank=True,
        default='en',
        help_text='Language code for the text (e.g., en, uz, ru).',
    )
    processing_time_ms = models.PositiveIntegerField(
        default=0,
        help_text='Total processing time in milliseconds.',
    )

    class Meta:
        db_table = 'optimizer_optimization_scan'
        verbose_name = 'Optimization Scan'
        verbose_name_plural = 'Optimization Scans'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_optscan_user_created',
            ),
            models.Index(
                fields=['scan_type', 'status'],
                name='idx_optscan_type_status',
            ),
        ]

    def __str__(self) -> str:
        return f'OptimizationScan {self.id} ({self.scan_type}) - {self.status}'


class ReadabilityResult(UUIDPrimaryKeyMixin):
    """
    Stores readability analysis results for an optimization scan.

    Contains scores from six standard readability formulas plus
    an overall grade level and actionable recommendations.
    """

    scan = models.OneToOneField(
        OptimizationScan,
        on_delete=models.CASCADE,
        related_name='readability_result',
    )
    flesch_kincaid = models.FloatField(
        default=0.0,
        help_text='Flesch-Kincaid Grade Level score.',
    )
    flesch_reading_ease = models.FloatField(
        default=0.0,
        help_text='Flesch Reading Ease score (0-100).',
    )
    gunning_fog = models.FloatField(
        default=0.0,
        help_text='Gunning Fog Index.',
    )
    coleman_liau = models.FloatField(
        default=0.0,
        help_text='Coleman-Liau Index.',
    )
    smog = models.FloatField(
        default=0.0,
        help_text='SMOG Index.',
    )
    ari = models.FloatField(
        default=0.0,
        help_text='Automated Readability Index.',
    )
    grade_level = models.CharField(
        max_length=50,
        blank=True,
        default='',
        help_text='Overall grade level description (e.g., "8th Grade").',
    )
    recommendations = models.JSONField(
        default=list,
        help_text='List of actionable readability improvement suggestions.',
    )

    class Meta:
        db_table = 'optimizer_readability_result'
        verbose_name = 'Readability Result'
        verbose_name_plural = 'Readability Results'

    def __str__(self) -> str:
        return f'Readability for {self.scan_id}: Grade {self.grade_level}'


class GrammarResult(UUIDPrimaryKeyMixin):
    """
    Stores grammar check results for an optimization scan.

    Contains the total error count, a structured list of individual errors
    with positions, and the fully corrected text.
    """

    scan = models.OneToOneField(
        OptimizationScan,
        on_delete=models.CASCADE,
        related_name='grammar_result',
    )
    total_errors = models.PositiveIntegerField(
        default=0,
        help_text='Total number of grammar errors found.',
    )
    errors = models.JSONField(
        default=list,
        help_text=(
            'List of error objects: '
            '[{position, original, suggestion, rule, severity}, ...]'
        ),
    )
    corrected_text = models.TextField(
        blank=True,
        default='',
        help_text='Text with all grammar corrections applied.',
    )

    class Meta:
        db_table = 'optimizer_grammar_result'
        verbose_name = 'Grammar Result'
        verbose_name_plural = 'Grammar Results'

    def __str__(self) -> str:
        return f'Grammar for {self.scan_id}: {self.total_errors} errors'


class SEOResult(UUIDPrimaryKeyMixin):
    """
    Stores SEO analysis results for an optimization scan.

    Covers keyword density, heading structure, meta description quality,
    content length analysis, and an overall SEO score.
    """

    scan = models.OneToOneField(
        OptimizationScan,
        on_delete=models.CASCADE,
        related_name='seo_result',
    )
    keyword_density = models.JSONField(
        default=dict,
        help_text='Keyword density analysis: {keyword: {count, density, status}}.',
    )
    heading_structure = models.JSONField(
        default=dict,
        help_text='Heading hierarchy analysis: {h1: count, h2: count, issues: []}.',
    )
    meta_description_suggestion = models.CharField(
        max_length=500,
        blank=True,
        default='',
        help_text='Suggested meta description for the content.',
    )
    content_length_analysis = models.JSONField(
        default=dict,
        help_text='Content length metrics: {word_count, recommended, status}.',
    )
    score = models.FloatField(
        default=0.0,
        help_text='Overall SEO score (0-100).',
    )
    recommendations = models.JSONField(
        default=list,
        help_text='List of SEO improvement recommendations.',
    )

    class Meta:
        db_table = 'optimizer_seo_result'
        verbose_name = 'SEO Result'
        verbose_name_plural = 'SEO Results'

    def __str__(self) -> str:
        return f'SEO for {self.scan_id}: score {self.score}'


class GEOResult(UUIDPrimaryKeyMixin):
    """
    Stores Generative Engine Optimization (GEO) results.

    Analyzes content readiness for AI-powered search engines and
    generative retrieval systems.
    """

    scan = models.OneToOneField(
        OptimizationScan,
        on_delete=models.CASCADE,
        related_name='geo_result',
    )
    structured_data_score = models.FloatField(
        default=0.0,
        help_text='Score for structured data readiness (0-100).',
    )
    faq_readiness = models.FloatField(
        default=0.0,
        help_text='FAQ schema readiness score (0-100).',
    )
    citation_score = models.FloatField(
        default=0.0,
        help_text='Citation and attribution quality score (0-100).',
    )
    recommendations = models.JSONField(
        default=list,
        help_text='List of GEO improvement recommendations.',
    )

    class Meta:
        db_table = 'optimizer_geo_result'
        verbose_name = 'GEO Result'
        verbose_name_plural = 'GEO Results'

    def __str__(self) -> str:
        return (
            f'GEO for {self.scan_id}: structured={self.structured_data_score}, '
            f'faq={self.faq_readiness}, citation={self.citation_score}'
        )
