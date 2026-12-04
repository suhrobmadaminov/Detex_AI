"""
Detex — Accounts Admin Configuration.

Full admin panel setup for User, Profile, and StyleFingerprint models.
"""

from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from import_export.admin import ImportExportModelAdmin

from .models import (
    EmailVerificationToken,
    PasswordResetToken,
    Profile,
    StyleFingerprint,
    User,
)


class ProfileInline(admin.StackedInline):
    """Inline admin for Profile within UserAdmin."""
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'
    fields = ['bio', 'organization', 'role', 'website', 'country']


@admin.register(User)
class UserAdmin(ImportExportModelAdmin, BaseUserAdmin):
    """Admin configuration for the custom User model."""

    list_display = [
        'email', 'full_name', 'plan_name', 'total_scans',
        'is_active', 'is_blocked', 'is_email_verified',
        'created_at', 'last_login_at',
    ]
    list_filter = [
        'is_active', 'is_blocked', 'is_email_verified',
        'is_superadmin', 'language', 'created_at',
    ]
    search_fields = ['email', 'full_name', 'username', 'telegram_id']
    readonly_fields = [
        'id', 'created_at', 'updated_at', 'last_login_at',
        'last_scan_at', 'total_scans', 'total_humanizations',
        'login_count',
    ]
    ordering = ['-created_at']
    list_per_page = 50
    inlines = [ProfileInline]

    fieldsets = (
        ('Account', {
            'fields': ('id', 'email', 'username', 'full_name', 'avatar', 'language', 'timezone'),
        }),
        ('Authentication', {
            'fields': ('password', 'telegram_id', 'google_id', 'is_email_verified'),
        }),
        ('Status', {
            'fields': ('is_active', 'is_blocked', 'blocked_reason', 'is_staff', 'is_superuser', 'is_superadmin'),
        }),
        ('Usage', {
            'fields': ('total_scans', 'total_humanizations', 'last_scan_at', 'login_count'),
        }),
        ('Permissions', {
            'fields': ('groups', 'user_permissions'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'last_login_at'),
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'password1', 'password2'),
        }),
    )

    actions = ['block_users', 'unblock_users', 'verify_emails']

    def plan_name(self, obj: User) -> str:
        """Display the user's current plan name."""
        subscription = getattr(obj, 'subscription', None)
        if subscription and subscription.status == 'active':
            return subscription.plan.display_name
        return 'Free'
    plan_name.short_description = 'Plan'

    @admin.action(description='Block selected users')
    def block_users(self, request, queryset) -> None:
        count = queryset.update(is_blocked=True)
        self.message_user(request, f'{count} users blocked.')

    @admin.action(description='Unblock selected users')
    def unblock_users(self, request, queryset) -> None:
        count = queryset.update(is_blocked=False, blocked_reason='')
        self.message_user(request, f'{count} users unblocked.')

    @admin.action(description='Mark emails as verified')
    def verify_emails(self, request, queryset) -> None:
        count = queryset.update(is_email_verified=True)
        self.message_user(request, f'{count} emails marked as verified.')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Admin configuration for Profile."""
    list_display = ['user', 'organization', 'role', 'country']
    search_fields = ['user__email', 'organization']
    raw_id_fields = ['user']


@admin.register(StyleFingerprint)
class StyleFingerprintAdmin(admin.ModelAdmin):
    """Admin configuration for StyleFingerprint."""
    list_display = [
        'user', 'avg_sentence_length', 'vocabulary_richness',
        'formality_level', 'is_active', 'created_at',
    ]
    list_filter = ['is_active', 'created_at']
    search_fields = ['user__email']
    raw_id_fields = ['user']


@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    """Admin configuration for EmailVerificationToken."""
    list_display = ['user', 'is_used', 'created_at', 'expires_at']
    list_filter = ['is_used']
    search_fields = ['user__email']
    raw_id_fields = ['user']


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    """Admin configuration for PasswordResetToken."""
    list_display = ['user', 'is_used', 'created_at', 'expires_at']
    list_filter = ['is_used']
    search_fields = ['user__email']
    raw_id_fields = ['user']
