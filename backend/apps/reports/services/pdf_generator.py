"""
Detex -- PDF Generator Service.

Renders detection scan results into HTML and converts to PDF using WeasyPrint.
Uploads generated files to cloud storage (S3-compatible).
"""

from __future__ import annotations

import logging
from io import BytesIO
from typing import Any

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger(__name__)


class PDFGenerator:
    """
    Generates PDF reports from detection scan results.

    Renders an HTML template with scan data, converts to PDF using
    WeasyPrint, and optionally uploads to S3-compatible storage.

    Usage::

        generator = PDFGenerator()
        pdf_bytes = generator.render_report(scan_result_data)
        url = generator.upload_to_storage(pdf_bytes, filename="report.pdf")
    """

    REPORT_TEMPLATE = 'reports/report.html'
    CERTIFICATE_TEMPLATE = 'reports/certificate.html'

    def render_report(self, scan_result: dict[str, Any]) -> bytes:
        """
        Render a detection scan result into a PDF document.

        Args:
            scan_result: Dictionary containing scan and result data.
                Expected keys: scan_id, scan_type, status, text,
                ai_percentage, human_percentage, classification,
                sentence_scores, word_highlights, created_at.

        Returns:
            PDF file content as bytes.
        """
        context = self._build_report_context(scan_result)
        html_content = self._render_html(self.REPORT_TEMPLATE, context)
        return self._html_to_pdf(html_content)

    def render_report_html(self, scan_result: dict[str, Any]) -> str:
        """
        Render a detection scan result into an HTML document.

        Args:
            scan_result: Dictionary containing scan and result data.

        Returns:
            HTML string of the rendered report.
        """
        context = self._build_report_context(scan_result)
        return self._render_html(self.REPORT_TEMPLATE, context)

    def render_certificate_pdf(self, certificate_data: dict[str, Any]) -> bytes:
        """
        Render a certificate into a PDF document.

        Args:
            certificate_data: Dictionary containing certificate fields.

        Returns:
            PDF file content as bytes.
        """
        context = {
            'certificate': certificate_data,
            'generated_at': timezone.now(),
            'site_name': getattr(settings, 'SITE_NAME', 'Detex'),
            'site_url': getattr(settings, 'SITE_URL', 'https://detex.uz'),
        }
        html_content = self._render_html(self.CERTIFICATE_TEMPLATE, context)
        return self._html_to_pdf(html_content)

    def upload_to_storage(self, file_bytes: bytes, filename: str) -> str:
        """
        Upload file bytes to S3-compatible cloud storage.

        Args:
            file_bytes: The file content as bytes.
            filename: The target filename (including path prefix).

        Returns:
            The public URL of the uploaded file.
        """
        try:
            import boto3
            from botocore.config import Config as BotoConfig

            s3_config = getattr(settings, 'AWS_S3_CONFIG', {})
            s3_client = boto3.client(
                's3',
                aws_access_key_id=s3_config.get('access_key', settings.AWS_ACCESS_KEY_ID),
                aws_secret_access_key=s3_config.get(
                    'secret_key', settings.AWS_SECRET_ACCESS_KEY,
                ),
                region_name=s3_config.get('region', getattr(settings, 'AWS_S3_REGION_NAME', 'us-east-1')),
                endpoint_url=s3_config.get('endpoint_url', getattr(settings, 'AWS_S3_ENDPOINT_URL', None)),
                config=BotoConfig(signature_version='s3v4'),
            )

            bucket = s3_config.get('bucket', getattr(settings, 'AWS_STORAGE_BUCKET_NAME', 'detex-reports'))
            key = f'reports/{filename}'

            s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=file_bytes,
                ContentType='application/pdf',
                ACL='public-read',
            )

            # Build public URL
            custom_domain = getattr(settings, 'AWS_S3_CUSTOM_DOMAIN', None)
            if custom_domain:
                url = f'https://{custom_domain}/{key}'
            else:
                endpoint = s3_config.get('endpoint_url', f'https://s3.amazonaws.com')
                url = f'{endpoint}/{bucket}/{key}'

            logger.info('Uploaded report to S3: %s', url)
            return url

        except ImportError:
            logger.warning(
                'boto3 not installed. Falling back to local file storage.'
            )
            return self._save_locally(file_bytes, filename)
        except Exception:
            logger.exception('Failed to upload to S3, falling back to local storage.')
            return self._save_locally(file_bytes, filename)

    def _build_report_context(self, scan_result: dict[str, Any]) -> dict[str, Any]:
        """Build the template context from scan result data."""
        return {
            'scan': scan_result,
            'generated_at': timezone.now(),
            'site_name': getattr(settings, 'SITE_NAME', 'Detex'),
            'site_url': getattr(settings, 'SITE_URL', 'https://detex.uz'),
            'ai_percentage': scan_result.get('ai_percentage', 0),
            'human_percentage': scan_result.get('human_percentage', 0),
            'classification': scan_result.get('classification', 'unknown'),
            'sentence_scores': scan_result.get('sentence_scores', []),
            'word_highlights': scan_result.get('word_highlights', []),
        }

    def _render_html(self, template_name: str, context: dict[str, Any]) -> str:
        """
        Render an HTML template with the given context.

        Falls back to a minimal inline template if the template file
        doesn't exist.
        """
        try:
            return render_to_string(template_name, context)
        except Exception:
            logger.warning(
                'Template %s not found. Using fallback template.', template_name,
            )
            return self._fallback_html(context)

    def _fallback_html(self, context: dict[str, Any]) -> str:
        """Generate a minimal HTML report when templates are not available."""
        scan = context.get('scan', {})
        return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>Detex Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; color: #333; }}
                h1 {{ color: #1a1a2e; border-bottom: 2px solid #16213e; padding-bottom: 10px; }}
                .score {{ font-size: 2em; font-weight: bold; margin: 20px 0; }}
                .ai {{ color: #e74c3c; }}
                .human {{ color: #27ae60; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #16213e; color: white; }}
                .footer {{ margin-top: 40px; color: #777; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <h1>{context.get('site_name', 'Detex')} - Detection Report</h1>
            <p>Generated: {context.get('generated_at', '')}</p>

            <h2>Results</h2>
            <div class="score">
                <span class="ai">AI: {scan.get('ai_percentage', 0):.1f}%</span> |
                <span class="human">Human: {scan.get('human_percentage', 0):.1f}%</span>
            </div>
            <p>Classification: <strong>{scan.get('classification', 'N/A')}</strong></p>

            <h2>Scan Details</h2>
            <table>
                <tr><th>Scan ID</th><td>{scan.get('scan_id', 'N/A')}</td></tr>
                <tr><th>Type</th><td>{scan.get('scan_type', 'N/A')}</td></tr>
                <tr><th>Status</th><td>{scan.get('status', 'N/A')}</td></tr>
                <tr><th>Word Count</th><td>{scan.get('word_count', 'N/A')}</td></tr>
            </table>

            <div class="footer">
                <p>This report was generated by {context.get('site_name', 'Detex')}.</p>
                <p>{context.get('site_url', '')}</p>
            </div>
        </body>
        </html>
        """

    def _html_to_pdf(self, html_content: str) -> bytes:
        """
        Convert HTML to PDF using WeasyPrint.

        Falls back to returning HTML bytes if WeasyPrint is not available.
        """
        try:
            from weasyprint import HTML
            pdf_buffer = BytesIO()
            HTML(
                string=html_content,
                encoding='utf-8',
            ).write_pdf(pdf_buffer)
            pdf_buffer.seek(0)
            return pdf_buffer.read()
        except ImportError:
            logger.warning(
                'WeasyPrint not installed. Returning HTML content as bytes.'
            )
            return html_content.encode('utf-8')
        except Exception as exc:
            logger.exception('WeasyPrint PDF generation failed.')
            raise RuntimeError(f'PDF generation failed: {exc}') from exc

    def _save_locally(self, file_bytes: bytes, filename: str) -> str:
        """Save file to local media directory as a fallback."""
        import os

        media_root = getattr(settings, 'MEDIA_ROOT', '/tmp/detex-media')
        reports_dir = os.path.join(media_root, 'reports')
        os.makedirs(reports_dir, exist_ok=True)

        filepath = os.path.join(reports_dir, filename)
        with open(filepath, 'wb') as f:
            f.write(file_bytes)

        media_url = getattr(settings, 'MEDIA_URL', '/media/')
        return f'{media_url}reports/{filename}'
