"""
Detex -- Reports Celery Tasks.

Async tasks for PDF report generation and certificate creation.
"""

from __future__ import annotations

import logging
from typing import Any

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name='reports.generate_pdf_report',
    max_retries=3,
    default_retry_delay=30,
    acks_late=True,
)
def generate_pdf_report(self, report_id: str) -> dict[str, Any]:
    """
    Generate a PDF report for a detection scan.

    Flow:
    1. Load the Report and associated Scan/ScanResult.
    2. Render HTML from template with scan data.
    3. Convert HTML to PDF using WeasyPrint.
    4. Upload PDF to S3-compatible storage.
    5. Update Report model with file path and status.

    Args:
        report_id: UUID string of the Report to generate.

    Returns:
        Dictionary with report ID and download URL.
    """
    from apps.detection.models import Scan
    from apps.reports.models import Report
    from apps.reports.services.pdf_generator import PDFGenerator

    try:
        report = Report.objects.select_related('scan').get(id=report_id)
    except Report.DoesNotExist:
        logger.error('Report %s not found.', report_id)
        return {'error': f'Report {report_id} not found.'}

    # Update status to generating
    report.status = 'generating'
    report.save(update_fields=['status'])

    try:
        scan = report.scan

        # Load scan result
        scan_result_data = {
            'scan_id': str(scan.id),
            'scan_type': scan.scan_type,
            'status': scan.status,
            'text': scan.text[:1000],  # Truncate for report
            'word_count': scan.word_count,
            'character_count': scan.character_count,
            'sentence_count': scan.sentence_count,
            'language_detected': scan.language_detected,
            'processing_time_ms': scan.processing_time_ms,
            'created_at': scan.created_at.isoformat(),
        }

        # Add result data if available
        if hasattr(scan, 'result'):
            result = scan.result
            scan_result_data.update({
                'ai_percentage': result.ai_percentage,
                'human_percentage': result.human_percentage,
                'classification': result.classification,
                'confidence': result.confidence,
                'sentence_scores': result.sentence_scores,
                'word_highlights': result.word_highlights,
            })

        generator = PDFGenerator()

        if report.format == 'pdf':
            file_bytes = generator.render_report(scan_result_data)
            filename = f'report_{report.id}.pdf'
            content_type = 'application/pdf'
        else:
            html_content = generator.render_report_html(scan_result_data)
            file_bytes = html_content.encode('utf-8')
            filename = f'report_{report.id}.html'
            content_type = 'text/html'

        # Upload to storage
        url = generator.upload_to_storage(file_bytes, filename)

        # Save file to model
        from django.core.files.base import ContentFile
        report.file.save(filename, ContentFile(file_bytes), save=False)
        report.status = 'completed'
        report.generated_at = timezone.now()
        report.save(update_fields=['file', 'status', 'generated_at'])

        logger.info('Report %s generated successfully.', report_id)

        return {
            'report_id': str(report.id),
            'download_url': url,
            'format': report.format,
        }

    except Exception as exc:
        report.status = 'failed'
        report.save(update_fields=['status'])
        logger.exception('Report generation failed for %s', report_id)

        # Retry on transient errors
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name='reports.generate_certificate',
    max_retries=3,
    default_retry_delay=30,
    acks_late=True,
)
def generate_certificate(self, scan_id: str, user_id: str) -> dict[str, Any]:
    """
    Generate an authenticity certificate for a detection scan.

    Flow:
    1. Load the Scan, ScanResult, and User.
    2. Analyze style match against user's historical writing.
    3. Compute all certificate scores.
    4. Generate QR code and certificate PDF.
    5. Create Certificate model instance.

    Args:
        scan_id: UUID string of the Scan to certify.
        user_id: UUID string of the User requesting the certificate.

    Returns:
        Dictionary with certificate ID and verification hash.
    """
    from django.contrib.auth import get_user_model
    from apps.detection.models import Scan
    from apps.reports.models import Certificate
    from apps.reports.services.certificate import CertificateService

    User = get_user_model()

    try:
        scan = Scan.objects.select_related('result').get(id=scan_id)
    except Scan.DoesNotExist:
        logger.error('Scan %s not found for certificate generation.', scan_id)
        return {'error': f'Scan {scan_id} not found.'}

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.error('User %s not found for certificate generation.', user_id)
        return {'error': f'User {user_id} not found.'}

    if not hasattr(scan, 'result'):
        logger.error('Scan %s has no result for certificate generation.', scan_id)
        return {'error': f'Scan {scan_id} has no result.'}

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

        logger.info(
            'Certificate %s generated for scan %s.', certificate.id, scan_id,
        )

        return {
            'certificate_id': str(certificate.id),
            'hash': certificate.hash,
            'authorship_confidence': certificate.authorship_confidence,
            'pdf_url': certificate.pdf_url,
        }

    except Exception as exc:
        logger.exception('Certificate generation failed for scan %s', scan_id)
        raise self.retry(exc=exc)
