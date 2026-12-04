"""
Detex — Detection Serializers.

Serializers for scan creation (text, file, URL, batch),
scan listing, scan detail, and full result with sentence scores.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import Scan, ScanBatch, ScanResult


class ScanTextCreateSerializer(serializers.Serializer):
    """Serializer for creating a text-based scan."""

    text = serializers.CharField(
        min_length=10,
        max_length=500000,
        help_text='Text content to analyze for AI detection.',
    )
    language = serializers.CharField(
        required=False,
        default='auto',
        help_text='Language code (en, ru, uz) or "auto" for detection.',
    )


class ScanFileCreateSerializer(serializers.Serializer):
    """Serializer for creating a file-based scan."""

    file = serializers.FileField(
        help_text='Upload a PDF, DOCX, or TXT file.',
    )
    language = serializers.CharField(
        required=False,
        default='auto',
    )

    def validate_file(self, value):
        from core.validators import validate_file_size, validate_file_type
        validate_file_type(value)
        validate_file_size(value)
        return value


class ScanURLCreateSerializer(serializers.Serializer):
    """Serializer for creating a URL-based scan."""

    url = serializers.URLField(
        help_text='URL to fetch and scan.',
    )
    language = serializers.CharField(
        required=False,
        default='auto',
    )

    def validate_url(self, value):
        from core.validators import validate_url
        return validate_url(value)


class ScanBatchCreateSerializer(serializers.Serializer):
    """Serializer for creating a batch scan."""

    files = serializers.ListField(
        child=serializers.FileField(),
        min_length=1,
        max_length=50,
        help_text='List of files to scan (max 50).',
    )
    language = serializers.CharField(
        required=False,
        default='auto',
    )


class ScanListSerializer(serializers.ModelSerializer):
    """Serializer for scan list view (compact)."""

    class Meta:
        model = Scan
        fields = [
            'id', 'scan_type', 'status', 'word_count',
            'language_detected', 'processing_time_ms',
            'original_filename', 'created_at',
        ]
        read_only_fields = fields


class ScanDetailSerializer(serializers.ModelSerializer):
    """Serializer for scan detail view (with result summary)."""

    result_summary = serializers.SerializerMethodField()

    class Meta:
        model = Scan
        fields = [
            'id', 'scan_type', 'status', 'text',
            'word_count', 'character_count', 'sentence_count',
            'language_detected', 'processing_time_ms',
            'original_filename', 'source_url',
            'error_message', 'result_summary', 'created_at',
        ]
        read_only_fields = fields

    def get_result_summary(self, obj: Scan) -> dict | None:
        result = getattr(obj, 'result', None)
        if not result:
            return None
        return {
            'ai_percentage': result.ai_percentage,
            'human_percentage': result.human_percentage,
            'classification': result.classification,
            'confidence': result.confidence,
        }


class ScanResultSerializer(serializers.ModelSerializer):
    """Full scan result with sentence scores and word highlights."""

    scan_id = serializers.UUIDField(source='scan.id', read_only=True)
    scan_type = serializers.CharField(source='scan.scan_type', read_only=True)
    word_count = serializers.IntegerField(source='scan.word_count', read_only=True)
    language_detected = serializers.CharField(source='scan.language_detected', read_only=True)
    processing_time_ms = serializers.IntegerField(source='scan.processing_time_ms', read_only=True)

    class Meta:
        model = ScanResult
        fields = [
            'id', 'scan_id', 'scan_type', 'word_count',
            'language_detected', 'processing_time_ms',
            'ai_percentage', 'human_percentage',
            'classification', 'confidence',
            'raw_score', 'calibrated_score',
            'sentence_scores', 'word_highlights',
            'layer_details', 'created_at',
        ]
        read_only_fields = fields
