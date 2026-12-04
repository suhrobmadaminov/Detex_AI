"""
Detex — Plagiarism Admin Configuration.

Admin panel for PlagiarismScan, PlagiarismMatch, FactCheckScan,
FactCheckResult, and FactClaim models.
"""

from __future__ import annotations

from django.contrib import admin

from .models import (
    FactCheckResult,
    FactCheckScan,
    FactClaim,
    PlagiarismMatch,
    PlagiarismScan,
)


class PlagiarismMatchInline(admin.TabularInline):
    """Inline admin for PlagiarismMatch within PlagiarismScanAdmin."""

    model = PlagiarismMatch
    can_delete = False
    readonly_fields = [
        'matched_text', 'source_url', 'source_title',
        'similarity_score', 'match_type',
        'position_start', 'position_end',
    ]
    extra = 0
    max_num = 50


class FactClaimInline(admin.StackedInline):
    """Inline admin for FactClaim within FactCheckResultAdmin."""

    model = FactClaim
    can_delete = False
    readonly_fields = [
        'claim_text', 'verification_status',
        'confidence', 'sources', 'explanation',
    ]
    extra = 0
    max_num = 50


@admin.register(PlagiarismScan)
class PlagiarismScanAdmin(admin.ModelAdmin):
    """Admin configuration for PlagiarismScan model."""

    list_display = [
        'id_short', 'user_email', 'status', 'word_count',
        'match_count_display', 'similarity_display',
        'processing_time_ms', 'created_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['user__email', 'text', 'task_id']
    readonly_fields = [
        'id', 'user', 'task_id', 'word_count',
        'processing_time_ms', 'created_at', 'updated_at',
    ]
    ordering = ['-created_at']
    list_per_page = 50
    raw_id_fields = ['user']
    inlines = [PlagiarismMatchInline]

    def id_short(self, obj: PlagiarismScan) -> str:
        """Display truncated UUID."""
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj: PlagiarismScan) -> str:
        """Display user email."""
        return obj.user.email
    user_email.short_description = 'User'

    def match_count_display(self, obj: PlagiarismScan) -> int:
        """Display number of matches found."""
        return obj.matches.count()
    match_count_display.short_description = 'Matches'

    def similarity_display(self, obj: PlagiarismScan) -> str:
        """Display overall similarity percentage."""
        return f'{obj.overall_similarity:.1f}%'
    similarity_display.short_description = 'Similarity'


@admin.register(PlagiarismMatch)
class PlagiarismMatchAdmin(admin.ModelAdmin):
    """Admin configuration for PlagiarismMatch model."""

    list_display = [
        'plagiarism_scan', 'match_type', 'similarity_score',
        'source_title_short', 'position_start', 'position_end',
    ]
    list_filter = ['match_type']
    search_fields = ['source_url', 'source_title', 'matched_text']
    readonly_fields = [
        'plagiarism_scan', 'matched_text', 'source_url', 'source_title',
        'similarity_score', 'match_type', 'position_start', 'position_end',
    ]
    raw_id_fields = ['plagiarism_scan']

    def source_title_short(self, obj: PlagiarismMatch) -> str:
        """Display truncated source title."""
        title = obj.source_title or obj.source_url
        return title[:60] + '...' if len(title) > 60 else title
    source_title_short.short_description = 'Source'


@admin.register(FactCheckScan)
class FactCheckScanAdmin(admin.ModelAdmin):
    """Admin configuration for FactCheckScan model."""

    list_display = [
        'id_short', 'user_email', 'status',
        'accuracy_display', 'claims_count_display',
        'processing_time_ms', 'created_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['user__email', 'text', 'task_id']
    readonly_fields = [
        'id', 'user', 'task_id',
        'processing_time_ms', 'created_at', 'updated_at',
    ]
    ordering = ['-created_at']
    list_per_page = 50
    raw_id_fields = ['user']

    def id_short(self, obj: FactCheckScan) -> str:
        """Display truncated UUID."""
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj: FactCheckScan) -> str:
        """Display user email."""
        return obj.user.email
    user_email.short_description = 'User'

    def accuracy_display(self, obj: FactCheckScan) -> str:
        """Display overall accuracy from the result."""
        try:
            return f'{obj.result.overall_accuracy:.1f}%'
        except FactCheckResult.DoesNotExist:
            return '\u2014'
    accuracy_display.short_description = 'Accuracy'

    def claims_count_display(self, obj: FactCheckScan) -> int | str:
        """Display number of claims checked."""
        try:
            return obj.result.claims.count()
        except FactCheckResult.DoesNotExist:
            return '\u2014'
    claims_count_display.short_description = 'Claims'


@admin.register(FactCheckResult)
class FactCheckResultAdmin(admin.ModelAdmin):
    """Admin configuration for FactCheckResult model."""

    list_display = [
        'fact_check_scan', 'overall_accuracy', 'claims_count',
    ]
    readonly_fields = ['fact_check_scan', 'overall_accuracy']
    raw_id_fields = ['fact_check_scan']
    inlines = [FactClaimInline]

    def claims_count(self, obj: FactCheckResult) -> int:
        """Display number of claims."""
        return obj.claims.count()
    claims_count.short_description = 'Claims'


@admin.register(FactClaim)
class FactClaimAdmin(admin.ModelAdmin):
    """Admin configuration for FactClaim model."""

    list_display = [
        'claim_text_short', 'verification_status',
        'confidence', 'fact_check',
    ]
    list_filter = ['verification_status']
    search_fields = ['claim_text', 'explanation']
    readonly_fields = [
        'fact_check', 'claim_text', 'verification_status',
        'confidence', 'sources', 'explanation',
    ]
    raw_id_fields = ['fact_check']

    def claim_text_short(self, obj: FactClaim) -> str:
        """Display truncated claim text."""
        text = obj.claim_text
        return text[:80] + '...' if len(text) > 80 else text
    claim_text_short.short_description = 'Claim'
