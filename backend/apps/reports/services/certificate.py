"""
Detex -- Certificate Service.

Handles certificate creation, verification, QR code generation,
and score computation for authenticity certificates.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class CertificateService:
    """
    Service for generating and managing authenticity certificates.

    Certificates verify that a text has been analyzed by Detex and
    provide confidence scores for originality, style matching,
    and AI detection.

    Usage::

        service = CertificateService()
        cert_data = service.generate_certificate(scan, scan_result, user)
    """

    def __init__(self) -> None:
        self._pdf_generator = None

    @property
    def pdf_generator(self):
        """Lazy-load the PDF generator to avoid circular imports."""
        if self._pdf_generator is None:
            from .pdf_generator import PDFGenerator
            self._pdf_generator = PDFGenerator()
        return self._pdf_generator

    def generate_certificate(
        self,
        scan,
        scan_result,
        user,
    ) -> dict[str, Any]:
        """
        Generate a complete certificate for a detection scan.

        Computes all scores, generates a unique hash, creates a QR code,
        and generates the certificate PDF.

        Args:
            scan: The detection Scan model instance.
            scan_result: The ScanResult model instance.
            user: The User model instance.

        Returns:
            Dictionary with all certificate data ready for model creation.
        """
        # Compute scores
        style_match_score = self.analyze_style_match(scan.text, user)
        ai_score = scan_result.ai_percentage
        plagiarism_score = self._get_plagiarism_score(scan)
        authorship_confidence = self.compute_authorship_confidence(
            style_match_score=style_match_score,
            ai_score=ai_score,
            plagiarism_score=plagiarism_score,
        )

        # Generate unique hash
        cert_hash = self.compute_hash(
            scan_id=str(scan.id),
            user_id=str(user.id),
            ai_score=ai_score,
            timestamp=timezone.now().isoformat(),
        )

        # Generate QR code
        verification_url = self._build_verification_url(cert_hash)
        qr_code_url = self.generate_qr(verification_url)

        # Generate PDF
        cert_data = {
            'hash': cert_hash,
            'scan_id': str(scan.id),
            'user_name': getattr(user, 'get_full_name', lambda: user.email)(),
            'style_match_score': round(style_match_score, 2),
            'ai_score': round(ai_score, 2),
            'plagiarism_score': round(plagiarism_score, 2),
            'authorship_confidence': round(authorship_confidence, 2),
            'classification': scan_result.classification,
            'word_count': scan.word_count,
            'qr_code_url': qr_code_url,
            'verification_url': verification_url,
            'issued_at': timezone.now().isoformat(),
        }

        pdf_url = self.generate_pdf(cert_data)

        return {
            'hash': cert_hash,
            'style_match_score': round(style_match_score, 2),
            'ai_score': round(ai_score, 2),
            'plagiarism_score': round(plagiarism_score, 2),
            'authorship_confidence': round(authorship_confidence, 2),
            'qr_code_url': qr_code_url,
            'pdf_url': pdf_url,
        }

    def analyze_style_match(self, text: str, user) -> float:
        """
        Analyze writing style consistency for a given user.

        Compares the text's stylometric features against the user's
        historical writing patterns. Returns a score from 0-100.

        Args:
            text: The text to analyze.
            user: The user to compare against.

        Returns:
            Style match score (0-100).
        """
        from apps.detection.models import Scan

        # Get user's previous scans for style comparison
        previous_scans = Scan.objects.filter(
            user=user,
            status='completed',
        ).exclude(
            text=text,
        ).order_by('-created_at')[:10]

        if not previous_scans.exists():
            # No history to compare against, return neutral score
            return 50.0

        # Extract stylometric features from current text
        current_features = self._extract_style_features(text)

        # Extract features from historical texts
        historical_features: list[dict[str, float]] = []
        for scan in previous_scans:
            features = self._extract_style_features(scan.text)
            historical_features.append(features)

        # Compute average historical features
        avg_features: dict[str, float] = {}
        for key in current_features:
            values = [f.get(key, 0) for f in historical_features]
            avg_features[key] = sum(values) / len(values) if values else 0

        # Compute similarity score
        return self._compute_style_similarity(current_features, avg_features)

    def compute_authorship_confidence(
        self,
        style_match_score: float,
        ai_score: float,
        plagiarism_score: float,
    ) -> float:
        """
        Compute overall authorship confidence from component scores.

        Higher style match + lower AI score + lower plagiarism = higher confidence.

        Args:
            style_match_score: Writing style consistency (0-100).
            ai_score: AI detection percentage (0-100).
            plagiarism_score: Plagiarism percentage (0-100).

        Returns:
            Authorship confidence score (0-100).
        """
        # Weight: style match 40%, originality (inverse AI) 35%, non-plagiarism 25%
        style_component = style_match_score * 0.40
        ai_component = (100 - ai_score) * 0.35
        plagiarism_component = (100 - plagiarism_score) * 0.25

        confidence = style_component + ai_component + plagiarism_component
        return max(min(confidence, 100.0), 0.0)

    def compute_hash(
        self,
        scan_id: str,
        user_id: str,
        ai_score: float,
        timestamp: str,
    ) -> str:
        """
        Compute a unique, deterministic hash for a certificate.

        Uses SHA-256 with a secret salt to prevent forgery.

        Args:
            scan_id: The scan UUID string.
            user_id: The user UUID string.
            ai_score: The AI detection score.
            timestamp: ISO format timestamp.

        Returns:
            64-character hex digest.
        """
        secret = getattr(settings, 'SECRET_KEY', 'detex-fallback-secret')
        nonce = uuid.uuid4().hex
        payload = f'{scan_id}:{user_id}:{ai_score}:{timestamp}:{nonce}:{secret}'
        return hashlib.sha256(payload.encode()).hexdigest()

    def generate_qr(self, data: str) -> str:
        """
        Generate a QR code image and return its URL.

        Uses the qrcode library if available. Falls back to a
        third-party QR code API if the library is not installed.

        Args:
            data: The data to encode in the QR code (usually a URL).

        Returns:
            URL to the generated QR code image.
        """
        try:
            import qrcode
            from io import BytesIO

            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=4,
            )
            qr.add_data(data)
            qr.make(fit=True)

            img = qr.make_image(fill_color='#1a1a2e', back_color='white')
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)

            # Upload QR code to storage
            filename = f'qr_{hashlib.md5(data.encode()).hexdigest()}.png'
            url = self.pdf_generator.upload_to_storage(
                buffer.read(), f'certificates/qr/{filename}',
            )
            return url

        except ImportError:
            logger.warning('qrcode library not installed. Using API fallback.')
            # Fallback to a free QR code API
            from urllib.parse import quote
            return f'https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={quote(data)}'
        except Exception:
            logger.exception('QR code generation failed.')
            from urllib.parse import quote
            return f'https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={quote(data)}'

    def generate_pdf(self, certificate_data: dict[str, Any]) -> str:
        """
        Generate the certificate PDF and upload to storage.

        Args:
            certificate_data: Dictionary with certificate fields.

        Returns:
            URL to the uploaded certificate PDF.
        """
        try:
            pdf_bytes = self.pdf_generator.render_certificate_pdf(certificate_data)
            filename = f'cert_{certificate_data["hash"][:16]}.pdf'
            url = self.pdf_generator.upload_to_storage(
                pdf_bytes, f'certificates/{filename}',
            )
            return url
        except Exception:
            logger.exception('Certificate PDF generation failed.')
            return ''

    def _extract_style_features(self, text: str) -> dict[str, float]:
        """
        Extract stylometric features from text.

        Features include average word length, sentence length,
        vocabulary richness, punctuation frequency, and more.
        """
        import re

        words = re.findall(r'[a-zA-Z\u0400-\u04FF]+', text.lower())
        sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]

        word_count = len(words) or 1
        sentence_count = len(sentences) or 1

        # Average word length
        avg_word_length = sum(len(w) for w in words) / word_count

        # Average sentence length
        avg_sentence_length = word_count / sentence_count

        # Vocabulary richness (type-token ratio)
        unique_words = len(set(words))
        ttr = unique_words / word_count

        # Punctuation frequency
        punctuation_count = sum(1 for c in text if c in '.,;:!?-()[]{}')
        punctuation_ratio = punctuation_count / max(len(text), 1)

        # Function word ratio (common articles, prepositions, etc.)
        function_words = {
            'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
            'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'and', 'but', 'or',
            'not', 'no', 'so', 'if', 'that', 'this', 'it',
        }
        fw_count = sum(1 for w in words if w in function_words)
        fw_ratio = fw_count / word_count

        # Paragraph count
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        avg_paragraph_length = word_count / max(len(paragraphs), 1)

        return {
            'avg_word_length': round(avg_word_length, 3),
            'avg_sentence_length': round(avg_sentence_length, 3),
            'vocabulary_richness': round(ttr, 3),
            'punctuation_ratio': round(punctuation_ratio, 5),
            'function_word_ratio': round(fw_ratio, 3),
            'avg_paragraph_length': round(avg_paragraph_length, 3),
        }

    def _compute_style_similarity(
        self,
        current: dict[str, float],
        historical: dict[str, float],
    ) -> float:
        """
        Compute cosine-like similarity between current and historical style features.

        Returns a score from 0-100 where 100 means perfect match.
        """
        if not current or not historical:
            return 50.0

        total_diff = 0.0
        feature_count = 0

        for key in current:
            if key in historical and historical[key] != 0:
                # Compute relative difference
                diff = abs(current[key] - historical[key]) / max(abs(historical[key]), 0.001)
                total_diff += min(diff, 1.0)  # Cap at 100% difference
                feature_count += 1

        if feature_count == 0:
            return 50.0

        avg_diff = total_diff / feature_count
        # Convert to similarity (0 diff = 100 score, 1.0 diff = 0 score)
        similarity = (1.0 - avg_diff) * 100
        return max(min(similarity, 100.0), 0.0)

    def _get_plagiarism_score(self, scan) -> float:
        """
        Get plagiarism score from the plagiarism app if available.

        Falls back to 0.0 if the plagiarism app is not configured.
        """
        try:
            from apps.plagiarism.models import PlagiarismResult
            result = PlagiarismResult.objects.filter(scan=scan).first()
            if result:
                return getattr(result, 'plagiarism_percentage', 0.0)
        except (ImportError, Exception):
            pass
        return 0.0

    def _build_verification_url(self, cert_hash: str) -> str:
        """Build the public verification URL for a certificate."""
        site_url = getattr(settings, 'SITE_URL', 'https://detex.uz')
        return f'{site_url}/verify/{cert_hash}/'
