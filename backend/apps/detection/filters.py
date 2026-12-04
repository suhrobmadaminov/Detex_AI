"""
Detex — Detection Filters.

FilterSet for filtering scans by type, status, classification, language, etc.
"""

from __future__ import annotations

import django_filters

from .models import Scan


class ScanFilterSet(django_filters.FilterSet):
    """Filter scans by multiple criteria."""

    scan_type = django_filters.ChoiceFilter(
        choices=[('text', 'Text'), ('file', 'File'), ('url', 'URL'), ('batch', 'Batch')],
    )
    status = django_filters.ChoiceFilter(
        choices=[('pending', 'Pending'), ('processing', 'Processing'),
                 ('completed', 'Completed'), ('failed', 'Failed')],
    )
    classification = django_filters.CharFilter(
        field_name='result__classification',
        lookup_expr='exact',
    )
    language = django_filters.CharFilter(
        field_name='language_detected',
        lookup_expr='exact',
    )
    created_after = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte',
    )
    created_before = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte',
    )
    min_words = django_filters.NumberFilter(
        field_name='word_count',
        lookup_expr='gte',
    )
    max_words = django_filters.NumberFilter(
        field_name='word_count',
        lookup_expr='lte',
    )

    class Meta:
        model = Scan
        fields = [
            'scan_type', 'status', 'classification',
            'language', 'created_after', 'created_before',
            'min_words', 'max_words',
        ]
