"""
Detex -- Reports Views.

API views for report generation, download, sharing, and certificate verification.
"""

from __future__ import annotations

import logging
import secrets
from datetime import timedelta

from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from apps.detection.models import Scan

from .models import Certificate, Report, ShareableLink
from .serializers import (
    CertificateCreateSerializer,
    CertificateSerializer,
    CertificateVerifySerializer,
    ReportCreateSerializer,
    ReportSerializer,
    ShareableLinkCreateSerializer,
    ShareableLinkSerializer,
)

logger = logging.getLogger(__name__)


class GenerateReportView(APIView):
    """
    Generate a report for a detection scan.

    POST /api/v1/reports/generate/<uuid:scan_id>/

    Creates a Report record and dispatches an async task to generate
    the PDF/HTML file. Returns the report metadata immediately.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Generate report',
        description='Initiate report generation for a detection scan. Returns report metadata immediately while generation proceeds asynchronously.',
        tags=['Reports'],
    )
    def post(self, request: Request, scan_id) -> Response:
        """Initiate report generation for a scan."""
        scan = get_object_or_404(
            Scan, id=scan_id, user=request.user,
        )

        serializer = ReportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        report_format = serializer.validated_data.get('format', 'pdf')

        report = Report.objects.create(
            scan=scan,
            user=request.user,
            format=report_format,
            status='pending',
        )

        # Dispatch async task
        try:
            from .tasks import generate_pdf_report
            generate_pdf_report.delay(str(report.id))
        except Exception:
            logger.warning(
                'Celery not available. Generating report synchronously for %s.',
                report.id,
            )
            self._generate_sync(report, scan)

        return Response(
            ReportSerializer(report, context={'request': request}).data,
            status=status.HTTP_202_ACCEPTED,
        )

    def _generate_sync(self, report: Report, scan: Scan) -> None:
        """Fallback synchronous report generation when Celery is not available."""
        from .services.pdf_generator import PDFGenerator

        try:
            report.status = 'generating'
            report.save(update_fields=['status'])

            scan_result_data = {
                'scan_id': str(scan.id),
                'scan_type': scan.scan_type,
                'status': scan.status,
                'text': scan.text[:1000],
                'word_count': scan.word_count,
                'ai_percentage': 0,
                'human_percentage': 0,
                'classification': 'unknown',
                'sentence_scores': [],
                'word_highlights': [],
            }

            if hasattr(scan, 'result'):
                result = scan.result
                scan_result_data.update({
                    'ai_percentage': result.ai_percentage,
                    'human_percentage': result.human_percentage,
                    'classification': result.classification,
                })

            generator = PDFGenerator()
            if report.format == 'pdf':
                file_bytes = generator.render_report(scan_result_data)
                filename = f'report_{report.id}.pdf'
            else:
                html = generator.render_report_html(scan_result_data)
                file_bytes = html.encode('utf-8')
                filename = f'report_{report.id}.html'

            from django.core.files.base import ContentFile
            report.file.save(filename, ContentFile(file_bytes), save=False)
            report.status = 'completed'
            report.generated_at = timezone.now()
            report.save(update_fields=['file', 'status', 'generated_at'])

        except Exception:
            report.status = 'failed'
            report.save(update_fields=['status'])
            logger.exception('Synchronous report generation failed for %s', report.id)


class DownloadReportView(APIView):
    """
    Download a generated report.

    GET /api/v1/reports/<uuid:id>/download/
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Download report',
        description='Download a completed report file in its original format (PDF or HTML).',
        tags=['Reports'],
    )
    def get(self, request: Request, id) -> HttpResponse:
        """Download the report file."""
        report = get_object_or_404(
            Report, id=id, user=request.user,
        )

        if report.status != 'completed' or not report.file:
            return Response(
                {'error': 'Report is not ready for download.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        content_type = (
            'application/pdf' if report.format == 'pdf' else 'text/html'
        )
        extension = report.format

        response = FileResponse(
            report.file.open('rb'),
            content_type=content_type,
        )
        response['Content-Disposition'] = (
            f'attachment; filename="detex_report_{report.id}.{extension}"'
        )
        return response


class ShareReportView(APIView):
    """
    Create a shareable link for a report.

    POST /api/v1/reports/<uuid:id>/share/
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Share report',
        description='Create a shareable link for a completed report with an optional expiration time.',
        tags=['Reports'],
    )
    def post(self, request: Request, id) -> Response:
        """Create a shareable link for the specified report."""
        report = get_object_or_404(
            Report, id=id, user=request.user,
        )

        if report.status != 'completed':
            return Response(
                {'error': 'Cannot share a report that is not yet completed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ShareableLinkCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        expires_in_hours = serializer.validated_data.get('expires_in_hours')
        expires_at = None
        if expires_in_hours:
            expires_at = timezone.now() + timedelta(hours=expires_in_hours)

        link_hash = secrets.token_urlsafe(32)

        shareable_link = ShareableLink.objects.create(
            report=report,
            hash=link_hash,
            expires_at=expires_at,
        )

        return Response(
            ShareableLinkSerializer(
                shareable_link, context={'request': request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class VerifyCertificateView(APIView):
    """
    Verify a certificate by its hash.

    GET /api/v1/reports/verify/<str:hash>/

    This is a public endpoint -- no authentication required.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(
        summary='Verify certificate',
        description='Verify a certificate or shareable link by its hash. This is a public endpoint that requires no authentication.',
        tags=['Reports'],
    )
    def get(self, request: Request, hash: str) -> Response:
        """Look up and return certificate data by verification hash."""
        # Check shareable links first
        try:
            link = ShareableLink.objects.select_related(
                'report', 'report__scan',
            ).get(hash=hash)

            if not link.is_valid:
                return Response(
                    {'error': 'This link has expired or been deactivated.'},
                    status=status.HTTP_410_GONE,
                )

            link.increment_views()

            return Response(
                ReportSerializer(
                    link.report, context={'request': request},
                ).data,
                status=status.HTTP_200_OK,
            )
        except ShareableLink.DoesNotExist:
            pass

        # Check certificates
        try:
            certificate = Certificate.objects.get(hash=hash)
            return Response(
                CertificateVerifySerializer(certificate).data,
                status=status.HTTP_200_OK,
            )
        except Certificate.DoesNotExist:
            return Response(
                {'error': 'Certificate not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )


class CreateCertificateView(APIView):
    """
    Create an authenticity certificate for a detection scan.

    POST /api/v1/reports/certificate/

    Dispatches an async task to compute scores and generate
    the certificate PDF with QR code.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Create certificate',
        description='Create an authenticity certificate for a completed detection scan. Generates a PDF with QR code for verification.',
        tags=['Reports'],
    )
    def post(self, request: Request) -> Response:
        """Create a new certificate for a detection scan."""
        serializer = CertificateCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        scan_id = serializer.validated_data['scan_id']
        scan = get_object_or_404(
            Scan, id=scan_id, user=request.user, status='completed',
        )

        if not hasattr(scan, 'result'):
            return Response(
                {'error': 'Scan has no result. Cannot generate certificate.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if certificate already exists
        existing = Certificate.objects.filter(
            scan=scan, user=request.user,
        ).first()
        if existing:
            return Response(
                CertificateSerializer(existing).data,
                status=status.HTTP_200_OK,
            )

        # Dispatch async task
        try:
            from .tasks import generate_certificate
            task = generate_certificate.delay(str(scan.id), str(request.user.id))
            return Response(
                {
                    'detail': 'Certificate generation started.',
                    'task_id': task.id,
                    'scan_id': str(scan.id),
                },
                status=status.HTTP_202_ACCEPTED,
            )
        except Exception:
            logger.warning(
                'Celery not available. Generating certificate synchronously.'
            )
            return self._generate_sync(scan, request.user)

    def _generate_sync(self, scan, user) -> Response:
        """Fallback synchronous certificate generation."""
        from .services.certificate import CertificateService

        try:
            service = CertificateService()
            cert_data = service.generate_certificate(
                scan=scan,
                scan_result=scan.result,
                user=user,
            )

            certificate = Certificate.objects.create(
                user=user,
                scan=scan,
                hash=cert_data['hash'],
                style_match_score=cert_data['style_match_score'],
                ai_score=cert_data['ai_score'],
                plagiarism_score=cert_data['plagiarism_score'],
                authorship_confidence=cert_data['authorship_confidence'],
                qr_code_url=cert_data['qr_code_url'],
                pdf_url=cert_data['pdf_url'],
            )

            return Response(
                CertificateSerializer(certificate).data,
                status=status.HTTP_201_CREATED,
            )
        except Exception:
            logger.exception('Synchronous certificate generation failed.')
            return Response(
                {'error': 'Certificate generation failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
