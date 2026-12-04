"""
Detex — Detection Admin Configuration.

Admin panel for Scan, ScanResult, and ScanBatch models.
"""

from __future__ import annotations

from django.contrib import admin

from .models import Scan, ScanBatch, ScanResult


class ScanResultInline(admin.StackedInline):
    """Inline admin for ScanResult within ScanAdmin."""
    model = ScanResult
    can_delete = False
    readonly_fields = [
        'ai_percentage', 'human_percentage', 'classification',
        'confidence', 'raw_score', 'calibrated_score',
    ]
    extra = 0


@admin.register(Scan)
class ScanAdmin(admin.ModelAdmin):
    """Admin configuration for Scan model."""

    list_display = [
        'id_short', 'user_email', 'scan_type', 'status',
        'classification_display', 'ai_score_display',
        'word_count', 'language_detected',
        'processing_time_ms', 'created_at',
    ]
    list_filter = ['scan_type', 'status', 'language_detected', 'created_at']
    search_fields = ['user__email', 'text', 'original_filename']
    readonly_fields = [
        'id', 'user', 'task_id', 'word_count', 'character_count',
        'sentence_count', 'processing_time_ms', 'created_at', 'updated_at',
    ]
    ordering = ['-created_at']
    list_per_page = 50
    raw_id_fields = ['user', 'batch']
    inlines = [ScanResultInline]

    def id_short(self, obj: Scan) -> str:
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj: Scan) -> str:
        return obj.user.email
    user_email.short_description = 'User'

    def classification_display(self, obj: Scan) -> str:
        result = getattr(obj, 'result', None)
        return result.classification if result else '—'
    classification_display.short_description = 'Classification'

    def ai_score_display(self, obj: Scan) -> str:
        result = getattr(obj, 'result', None)
        return f'{result.ai_percentage}%' if result else '—'
    ai_score_display.short_description = 'AI %'


@admin.register(ScanResult)
class ScanResultAdmin(admin.ModelAdmin):
    """Admin configuration for ScanResult model."""

    list_display = [
        'scan', 'ai_percentage', 'human_percentage',
        'classification', 'confidence', 'created_at',
    ]
    list_filter = ['classification', 'confidence']
    readonly_fields = [
        'scan', 'ai_percentage', 'human_percentage',
        'classification', 'confidence', 'raw_score', 'calibrated_score',
    ]
    raw_id_fields = ['scan']


@admin.register(ScanBatch)
class ScanBatchAdmin(admin.ModelAdmin):
    """Admin configuration for ScanBatch model."""

    list_display = [
        'id', 'user', 'name', 'total_scans',
        'completed_scans', 'failed_scans', 'status', 'created_at',
    ]
    list_filter = ['status', 'created_at']
    raw_id_fields = ['user']
