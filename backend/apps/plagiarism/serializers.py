"""
Detex — Plagiarism Serializers.

Serializers for plagiarism check creation, result retrieval,
fact-check creation, and claim verification results.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import (
    FactCheckResult,
    FactCheckScan,
    FactClaim,
    PlagiarismMatch,
    PlagiarismScan,
)


# ──────────────────────────────────────────
# Plagiarism Serializers
# ──────────────────────────────────────────

class PlagiarismCheckCreateSerializer(serializers.Serializer):
    """Serializer for submitting text for plagiarism checking."""

    text = serializers.CharField(
        min_length=50,
        max_length=500000,
        help_text='Text content to check for plagiarism (min 50 characters).',
    )

    def validate_text(self, value: str) -> str:
        """Validate that the text has enough words for meaningful analysis."""
        word_count = len(value.split())
        if word_count < 10:
            raise serializers.ValidationError(
                'Text must contain at least 10 words for plagiarism detection.'
            )
        return value


class PlagiarismMatchSerializer(serializers.ModelSerializer):
    """Serializer for individual plagiarism match records."""

    class Meta:
        model = PlagiarismMatch
        fields = [
            'id', 'matched_text', 'source_url', 'source_title',
            'similarity_score', 'match_type',
            'position_start', 'position_end',
        ]
        read_only_fields = fields


class PlagiarismScanListSerializer(serializers.ModelSerializer):
    """Compact serializer for plagiarism scan list views."""

    overall_similarity = serializers.FloatField(read_only=True)
    match_count = serializers.SerializerMethodField()

    class Meta:
        model = PlagiarismScan
        fields = [
            'id', 'status', 'word_count', 'processing_time_ms',
            'overall_similarity', 'match_count', 'created_at',
        ]
        read_only_fields = fields

    def get_match_count(self, obj: PlagiarismScan) -> int:
        """Return the number of matches found."""
        return obj.matches.count()


class PlagiarismScanDetailSerializer(serializers.ModelSerializer):
    """Full serializer for plagiarism scan with all matches."""

    matches = PlagiarismMatchSerializer(many=True, read_only=True)
    overall_similarity = serializers.FloatField(read_only=True)

    class Meta:
        model = PlagiarismScan
        fields = [
            'id', 'status', 'text', 'word_count',
            'processing_time_ms', 'task_id', 'error_message',
            'overall_similarity', 'matches',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields


# ──────────────────────────────────────────
# Fact Check Serializers
# ──────────────────────────────────────────

class FactCheckCreateSerializer(serializers.Serializer):
    """Serializer for submitting text for fact-checking."""

    text = serializers.CharField(
        min_length=20,
        max_length=200000,
        help_text='Text content to fact-check (min 20 characters).',
    )

    def validate_text(self, value: str) -> str:
        """Validate that the text has enough content for fact-checking."""
        word_count = len(value.split())
        if word_count < 5:
            raise serializers.ValidationError(
                'Text must contain at least 5 words for fact-checking.'
            )
        return value


class FactClaimSerializer(serializers.ModelSerializer):
    """Serializer for individual fact claim verification results."""

    class Meta:
        model = FactClaim
        fields = [
            'id', 'claim_text', 'verification_status',
            'confidence', 'sources', 'explanation',
        ]
        read_only_fields = fields


class FactCheckResultSerializer(serializers.ModelSerializer):
    """Serializer for fact-check results with all claims."""

    claims = FactClaimSerializer(many=True, read_only=True)

    class Meta:
        model = FactCheckResult
        fields = [
            'id', 'overall_accuracy', 'claims',
        ]
        read_only_fields = fields


class FactCheckScanListSerializer(serializers.ModelSerializer):
    """Compact serializer for fact-check scan list views."""

    result_summary = serializers.SerializerMethodField()

    class Meta:
        model = FactCheckScan
        fields = [
            'id', 'status', 'processing_time_ms',
            'result_summary', 'created_at',
        ]
        read_only_fields = fields

    def get_result_summary(self, obj: FactCheckScan) -> dict | None:
        """Return a compact summary of the fact-check result."""
        try:
            result = obj.result
            return {
                'overall_accuracy': result.overall_accuracy,
                'total_claims': result.claims.count(),
            }
        except FactCheckResult.DoesNotExist:
            return None


class FactCheckScanDetailSerializer(serializers.ModelSerializer):
    """Full serializer for fact-check scan with results and claims."""

    result = FactCheckResultSerializer(read_only=True)

    class Meta:
        model = FactCheckScan
        fields = [
            'id', 'status', 'text', 'processing_time_ms',
            'task_id', 'result',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields
