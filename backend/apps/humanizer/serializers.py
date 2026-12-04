"""
Detex — Humanizer Serializers.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import HumanizeRequest, HumanizeResult


class HumanizeCreateSerializer(serializers.Serializer):
    """Serializer for creating a humanization request."""

    text = serializers.CharField(
        min_length=10,
        max_length=200000,
        help_text='AI-generated text to humanize.',
    )
    language = serializers.CharField(required=False, default='auto')
    readability = serializers.ChoiceField(
        choices=['high_school', 'university', 'doctorate', 'journalist', 'marketing'],
        default='university',
    )
    purpose = serializers.ChoiceField(
        choices=['general', 'essay', 'email', 'marketing', 'story', 'business', 'academic'],
        default='general',
    )
    intensity = serializers.ChoiceField(
        choices=['light', 'balanced', 'deep'],
        default='balanced',
    )
    use_style_fingerprint = serializers.BooleanField(required=False, default=False)


class HumanizeResultSerializer(serializers.ModelSerializer):
    """Serializer for humanization result display."""

    request_id = serializers.UUIDField(source='request.id', read_only=True)
    original_text = serializers.CharField(source='request.original_text', read_only=True)
    settings = serializers.SerializerMethodField()

    class Meta:
        model = HumanizeResult
        fields = [
            'id', 'request_id', 'original_text', 'humanized_text',
            'meaning_preservation', 'ai_score_before', 'ai_score_after',
            'grammar_score', 'fluency_score',
            'iterations_count', 'iteration_details',
            'original_word_count', 'humanized_word_count',
            'settings', 'created_at',
        ]
        read_only_fields = fields

    def get_settings(self, obj: HumanizeResult) -> dict:
        req = obj.request
        return {
            'readability': req.readability,
            'purpose': req.purpose,
            'intensity': req.intensity,
            'language': req.language,
            'use_style_fingerprint': req.use_style_fingerprint,
        }


class HumanizeHistorySerializer(serializers.ModelSerializer):
    """Compact serializer for humanization history list."""

    ai_score_before = serializers.SerializerMethodField()
    ai_score_after = serializers.SerializerMethodField()

    class Meta:
        model = HumanizeRequest
        fields = [
            'id', 'status', 'word_count', 'readability', 'purpose',
            'intensity', 'processing_time_ms', 'ai_score_before',
            'ai_score_after', 'created_at',
        ]
        read_only_fields = fields

    def get_ai_score_before(self, obj: HumanizeRequest) -> float | None:
        result = getattr(obj, 'result', None)
        return result.ai_score_before if result else None

    def get_ai_score_after(self, obj: HumanizeRequest) -> float | None:
        result = getattr(obj, 'result', None)
        return result.ai_score_after if result else None
