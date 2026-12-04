"""
Detex -- Optimizer Serializers.

DRF serializers for optimization scan creation and result display.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import (
    GEOResult,
    GrammarResult,
    OptimizationScan,
    ReadabilityResult,
    SEOResult,
)


class OptimizationScanCreateSerializer(serializers.Serializer):
    """
    Serializer for creating a new optimization scan.

    Accepts the text to analyze and an optional language code.
    The scan_type is set by the view based on the endpoint.
    """

    text = serializers.CharField(
        min_length=10,
        help_text='Text to analyze (minimum 10 characters).',
    )
    language = serializers.CharField(
        max_length=10,
        default='en',
        required=False,
        help_text='Language code (e.g., en, uz, ru).',
    )
    target_keywords = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list,
        help_text='Target keywords for SEO analysis.',
    )


class OptimizationScanSerializer(serializers.ModelSerializer):
    """Serializer for displaying optimization scan metadata."""

    class Meta:
        model = OptimizationScan
        fields = [
            'id', 'scan_type', 'status', 'language',
            'processing_time_ms', 'created_at', 'updated_at',
        ]
        read_only_fields = fields


class ReadabilityResultSerializer(serializers.ModelSerializer):
    """Serializer for displaying readability analysis results."""

    scan = OptimizationScanSerializer(read_only=True)

    class Meta:
        model = ReadabilityResult
        fields = [
            'id', 'scan', 'flesch_kincaid', 'flesch_reading_ease',
            'gunning_fog', 'coleman_liau', 'smog', 'ari',
            'grade_level', 'recommendations',
        ]
        read_only_fields = fields


class GrammarResultSerializer(serializers.ModelSerializer):
    """Serializer for displaying grammar check results."""

    scan = OptimizationScanSerializer(read_only=True)

    class Meta:
        model = GrammarResult
        fields = [
            'id', 'scan', 'total_errors', 'errors', 'corrected_text',
        ]
        read_only_fields = fields


class SEOResultSerializer(serializers.ModelSerializer):
    """Serializer for displaying SEO analysis results."""

    scan = OptimizationScanSerializer(read_only=True)

    class Meta:
        model = SEOResult
        fields = [
            'id', 'scan', 'keyword_density', 'heading_structure',
            'meta_description_suggestion', 'content_length_analysis',
            'score', 'recommendations',
        ]
        read_only_fields = fields


class GEOResultSerializer(serializers.ModelSerializer):
    """Serializer for displaying GEO analysis results."""

    scan = OptimizationScanSerializer(read_only=True)

    class Meta:
        model = GEOResult
        fields = [
            'id', 'scan', 'structured_data_score', 'faq_readiness',
            'citation_score', 'recommendations',
        ]
        read_only_fields = fields
