"""
Detex -- Reports Serializers.

DRF serializers for reports, shareable links, and certificates.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import Certificate, Report, ShareableLink


class ReportCreateSerializer(serializers.Serializer):
    """Serializer for requesting report generation."""

    format = serializers.ChoiceField(
        choices=['pdf', 'html'],
        default='pdf',
        help_text='Output format for the report.',
    )


class ReportSerializer(serializers.ModelSerializer):
    """Serializer for displaying report details."""

    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            'id', 'scan', 'format', 'status',
            'generated_at', 'download_url', 'created_at',
        ]
        read_only_fields = fields

    def get_download_url(self, obj: Report) -> str | None:
        """Return the file URL if the report has been generated."""
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class ShareableLinkCreateSerializer(serializers.Serializer):
    """Serializer for creating a shareable link."""

    expires_in_hours = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=720,  # 30 days
        default=None,
        allow_null=True,
        help_text='Number of hours before the link expires. Null for no expiry.',
    )


class ShareableLinkSerializer(serializers.ModelSerializer):
    """Serializer for displaying shareable link details."""

    url = serializers.SerializerMethodField()

    class Meta:
        model = ShareableLink
        fields = [
            'id', 'hash', 'url', 'expires_at',
            'view_count', 'is_active', 'created_at',
        ]
        read_only_fields = fields

    def get_url(self, obj: ShareableLink) -> str:
        """Build the full shareable URL."""
        request = self.context.get('request')
        path = f'/api/v1/reports/verify/{obj.hash}/'
        if request:
            return request.build_absolute_uri(path)
        return path


class CertificateCreateSerializer(serializers.Serializer):
    """Serializer for requesting certificate creation."""

    scan_id = serializers.UUIDField(
        help_text='ID of the detection scan to certify.',
    )


class CertificateSerializer(serializers.ModelSerializer):
    """Serializer for displaying certificate details."""

    class Meta:
        model = Certificate
        fields = [
            'id', 'hash', 'scan', 'style_match_score',
            'ai_score', 'plagiarism_score', 'authorship_confidence',
            'qr_code_url', 'pdf_url', 'created_at',
        ]
        read_only_fields = fields


class CertificateVerifySerializer(serializers.ModelSerializer):
    """
    Public serializer for certificate verification.

    Shows verification data without sensitive user information.
    """

    verified = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            'hash', 'style_match_score', 'ai_score',
            'plagiarism_score', 'authorship_confidence',
            'qr_code_url', 'pdf_url', 'created_at', 'verified',
        ]
        read_only_fields = fields

    def get_verified(self, obj: Certificate) -> bool:
        """Certificate is verified if it exists in the database."""
        return True
