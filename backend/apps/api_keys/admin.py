"""
Detex -- API Keys Admin Configuration.

Django admin registration for API keys and usage logs.
"""

from django.contrib import admin

from .models import APIKey, APIUsageLog


class APIUsageLogInline(admin.TabularInline):
    """Inline for recent usage logs on the API key admin page."""

    model = APIUsageLog
    extra = 0
    readonly_fields = [
        'id', 'endpoint', 'method', 'status_code',
        'response_time_ms', 'ip_address', 'created_at',
    ]
    ordering = ['-created_at']
    max_num = 20

    def has_add_permission(self, request, obj=None):
        """Usage logs are created automatically, not manually."""
        return False


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    """Admin configuration for APIKey."""

    list_display = [
        'prefix', 'name', 'user', 'is_active',
        'last_used_at', 'expires_at', 'created_at',
    ]
    list_filter = ['is_active', 'created_at', 'expires_at']
    search_fields = ['name', 'prefix', 'user__email']
    readonly_fields = ['id', 'prefix', 'hashed_key', 'created_at', 'updated_at']
    raw_id_fields = ['user']
    ordering = ['-created_at']
    inlines = [APIUsageLogInline]

    fieldsets = (
        (None, {
            'fields': ('id', 'user', 'name'),
        }),
        ('Key Details', {
            'fields': ('prefix', 'hashed_key', 'is_active'),
        }),
        ('Timestamps', {
            'fields': ('last_used_at', 'expires_at', 'created_at', 'updated_at'),
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user')


@admin.register(APIUsageLog)
class APIUsageLogAdmin(admin.ModelAdmin):
    """Admin configuration for APIUsageLog."""

    list_display = [
        'id', 'api_key', 'endpoint', 'method',
        'status_code', 'response_time_ms', 'ip_address', 'created_at',
    ]
    list_filter = ['method', 'status_code', 'created_at']
    search_fields = ['endpoint', 'ip_address', 'api_key__prefix']
    readonly_fields = [
        'id', 'api_key', 'endpoint', 'method', 'status_code',
        'response_time_ms', 'ip_address', 'created_at',
    ]
    raw_id_fields = ['api_key']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        """Usage logs are created automatically, not manually."""
        return False

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('api_key')
