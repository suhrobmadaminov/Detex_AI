"""
Detex -- Optimizer Admin Configuration.

Django admin registration for optimization scans and result models.
"""

from django.contrib import admin

from .models import (
    GEOResult,
    GrammarResult,
    OptimizationScan,
    ReadabilityResult,
    SEOResult,
)


class ReadabilityResultInline(admin.StackedInline):
    """Inline for readability results on the scan admin page."""

    model = ReadabilityResult
    extra = 0
    readonly_fields = [
        'id', 'flesch_kincaid', 'flesch_reading_ease', 'gunning_fog',
        'coleman_liau', 'smog', 'ari', 'grade_level', 'recommendations',
    ]


class GrammarResultInline(admin.StackedInline):
    """Inline for grammar results on the scan admin page."""

    model = GrammarResult
    extra = 0
    readonly_fields = ['id', 'total_errors', 'errors', 'corrected_text']


class SEOResultInline(admin.StackedInline):
    """Inline for SEO results on the scan admin page."""

    model = SEOResult
    extra = 0
    readonly_fields = [
        'id', 'keyword_density', 'heading_structure',
        'meta_description_suggestion', 'content_length_analysis',
        'score', 'recommendations',
    ]


class GEOResultInline(admin.StackedInline):
    """Inline for GEO results on the scan admin page."""

    model = GEOResult
    extra = 0
    readonly_fields = [
        'id', 'structured_data_score', 'faq_readiness',
        'citation_score', 'recommendations',
    ]


@admin.register(OptimizationScan)
class OptimizationScanAdmin(admin.ModelAdmin):
    """Admin configuration for OptimizationScan."""

    list_display = [
        'id', 'user', 'scan_type', 'status', 'language',
        'processing_time_ms', 'created_at',
    ]
    list_filter = ['scan_type', 'status', 'language', 'created_at']
    search_fields = ['id', 'user__email', 'text']
    readonly_fields = ['id', 'created_at', 'updated_at']
    raw_id_fields = ['user']
    ordering = ['-created_at']
    inlines = [
        ReadabilityResultInline,
        GrammarResultInline,
        SEOResultInline,
        GEOResultInline,
    ]

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user')


@admin.register(ReadabilityResult)
class ReadabilityResultAdmin(admin.ModelAdmin):
    """Admin configuration for ReadabilityResult."""

    list_display = [
        'id', 'scan', 'flesch_kincaid', 'flesch_reading_ease',
        'gunning_fog', 'grade_level',
    ]
    list_filter = ['grade_level']
    search_fields = ['scan__id']
    readonly_fields = ['id']
    raw_id_fields = ['scan']


@admin.register(GrammarResult)
class GrammarResultAdmin(admin.ModelAdmin):
    """Admin configuration for GrammarResult."""

    list_display = ['id', 'scan', 'total_errors']
    search_fields = ['scan__id']
    readonly_fields = ['id']
    raw_id_fields = ['scan']


@admin.register(SEOResult)
class SEOResultAdmin(admin.ModelAdmin):
    """Admin configuration for SEOResult."""

    list_display = ['id', 'scan', 'score']
    search_fields = ['scan__id']
    readonly_fields = ['id']
    raw_id_fields = ['scan']


@admin.register(GEOResult)
class GEOResultAdmin(admin.ModelAdmin):
    """Admin configuration for GEOResult."""

    list_display = [
        'id', 'scan', 'structured_data_score',
        'faq_readiness', 'citation_score',
    ]
    search_fields = ['scan__id']
    readonly_fields = ['id']
    raw_id_fields = ['scan']
