"""Detex — Humanizer Admin Configuration."""

from django.contrib import admin
from .models import HumanizeRequest, HumanizeResult


class HumanizeResultInline(admin.StackedInline):
    model = HumanizeResult
    can_delete = False
    readonly_fields = [
        'humanized_text', 'meaning_preservation', 'ai_score_before',
        'ai_score_after', 'grammar_score', 'fluency_score',
        'iterations_count', 'original_word_count', 'humanized_word_count',
    ]
    extra = 0


@admin.register(HumanizeRequest)
class HumanizeRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id_short', 'user_email', 'status', 'word_count', 'readability',
        'purpose', 'intensity', 'processing_time_ms', 'created_at',
    ]
    list_filter = ['status', 'readability', 'purpose', 'intensity', 'created_at']
    search_fields = ['user__email']
    raw_id_fields = ['user']
    inlines = [HumanizeResultInline]
    ordering = ['-created_at']

    def id_short(self, obj):
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'


@admin.register(HumanizeResult)
class HumanizeResultAdmin(admin.ModelAdmin):
    list_display = [
        'request', 'ai_score_before', 'ai_score_after',
        'meaning_preservation', 'iterations_count', 'created_at',
    ]
    list_filter = ['iterations_count']
    raw_id_fields = ['request']
