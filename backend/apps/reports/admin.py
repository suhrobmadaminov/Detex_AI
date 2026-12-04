"""
Detex -- Reports Admin Configuration.

Django admin registration for reports, shareable links, and certificates.
"""

from django.contrib import admin

from .models import Certificate, Report, ShareableLink


class ShareableLinkInline(admin.TabularInline):
    """Inline for shareable links on the report admin page."""

    model = ShareableLink
    extra = 0
    readonly_fields = [
        'id', 'hash', 'expires_at', 'view_count',
        'is_active', 'created_at', 'updated_at',
    ]
    max_num = 10


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """Admin configuration for Report."""

    list_display = [
        'id', 'user', 'scan', 'format', 'status',
        'generated_at', 'created_at',
    ]
    list_filter = ['format', 'status', 'created_at']
    search_fields = ['id', 'user__email', 'scan__id']
    readonly_fields = ['id', 'created_at', 'updated_at']
    raw_id_fields = ['user', 'scan']
    ordering = ['-created_at']
    inlines = [ShareableLinkInline]

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user', 'scan')


@admin.register(ShareableLink)
class ShareableLinkAdmin(admin.ModelAdmin):
    """Admin configuration for ShareableLink."""

    list_display = [
        'hash_preview', 'report', 'is_active',
        'view_count', 'expires_at', 'created_at',
    ]
    list_filter = ['is_active', 'created_at', 'expires_at']
    search_fields = ['hash', 'report__id']
    readonly_fields = ['id', 'hash', 'created_at', 'updated_at']
    raw_id_fields = ['report']
    ordering = ['-created_at']

    @admin.display(description='Hash')
    def hash_preview(self, obj: ShareableLink) -> str:
        """Show truncated hash for readability."""
        return f'{obj.hash[:16]}...'

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('report')


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    """Admin configuration for Certificate."""

    list_display = [
        'hash_preview', 'user', 'scan',
        'authorship_confidence', 'ai_score',
        'style_match_score', 'plagiarism_score', 'created_at',
    ]
    list_filter = ['created_at']
    search_fields = ['hash', 'user__email', 'scan__id']
    readonly_fields = [
        'id', 'hash', 'created_at', 'updated_at',
        'qr_code_url', 'pdf_url',
    ]
    raw_id_fields = ['user', 'scan']
    ordering = ['-created_at']

    fieldsets = (
        (None, {
            'fields': ('id', 'user', 'scan', 'hash'),
        }),
        ('Scores', {
            'fields': (
                'style_match_score', 'ai_score',
                'plagiarism_score', 'authorship_confidence',
            ),
        }),
        ('Assets', {
            'fields': ('qr_code_url', 'pdf_url'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )

    @admin.display(description='Hash')
    def hash_preview(self, obj: Certificate) -> str:
        """Show truncated hash for readability."""
        return f'{obj.hash[:16]}...'

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user', 'scan')
