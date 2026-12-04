"""
Detex — Reports View Tests.

Tests for GenerateReportView, VerifyCertificateView, and CreateCertificateView.
"""

from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.detection.models import Scan, ScanResult
from apps.reports.models import Certificate, Report, ShareableLink


class GenerateReportViewTests(TestCase):
    """Tests for the GenerateReportView endpoint."""

    def setUp(self):
        """Create test user, scan, and client."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='report@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='Test text for report generation.',
            scan_type='text',
            status='completed',
        )
        ScanResult.objects.create(
            scan=self.scan,
            ai_percentage=45.0,
            human_percentage=55.0,
            classification='mixed',
            confidence='medium',
        )
        self.url = f'/api/v1/reports/generate/{self.scan.id}/'

    def test_requires_auth(self):
        """Report generation should require authentication."""
        response = self.client.post(self.url, {'format': 'pdf'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.reports.views.generate_pdf_report')
    def test_authenticated_user_can_generate(self, mock_task):
        """Authenticated user should be able to generate a report for their scan."""
        mock_task.delay.return_value.id = 'fake-task-id'
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, {'format': 'pdf'}, format='json')
        self.assertIn(response.status_code, [
            status.HTTP_202_ACCEPTED,
            status.HTTP_200_OK,
        ])
        self.assertTrue(Report.objects.filter(scan=self.scan).exists())

    def test_other_user_cannot_generate(self):
        """User should not be able to generate report for another user's scan."""
        other_user = User.objects.create_user(
            email='other_report@example.com',
            password='Pass1234!',
        )
        self.client.force_authenticate(user=other_user)
        response = self.client.post(self.url, {'format': 'pdf'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class VerifyCertificateViewTests(TestCase):
    """Tests for the VerifyCertificateView endpoint (public)."""

    def setUp(self):
        """Create test certificate and client."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='verify@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='Certificate test text.',
            scan_type='text',
            status='completed',
        )
        self.certificate = Certificate.objects.create(
            user=self.user,
            scan=self.scan,
            hash='test-cert-hash-abc123',
            ai_score=25.0,
            authorship_confidence=85.0,
        )

    def test_verify_valid_certificate(self):
        """Valid certificate hash should return certificate data."""
        url = f'/api/v1/reports/verify/{self.certificate.hash}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_verify_invalid_hash_returns_404(self):
        """Invalid hash should return 404."""
        url = '/api/v1/reports/verify/nonexistent-hash-xyz/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_verify_is_public(self):
        """Verification endpoint should not require authentication."""
        url = f'/api/v1/reports/verify/{self.certificate.hash}/'
        response = self.client.get(url)
        # Should not return 401
        self.assertNotEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_verify_shareable_link(self):
        """Valid shareable link hash should return report data."""
        report = Report.objects.create(
            scan=self.scan,
            user=self.user,
            format='pdf',
            status='completed',
        )
        link = ShareableLink.objects.create(
            report=report,
            hash='shareable-link-hash-abc',
            is_active=True,
        )
        url = f'/api/v1/reports/verify/{link.hash}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class CreateCertificateViewTests(TestCase):
    """Tests for the CreateCertificateView endpoint."""

    def setUp(self):
        """Create test user, scan, and client."""
        self.client = APIClient()
        self.url = '/api/v1/reports/certificate/'
        self.user = User.objects.create_user(
            email='cert@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='Text for certificate.',
            scan_type='text',
            status='completed',
        )
        ScanResult.objects.create(
            scan=self.scan,
            ai_percentage=15.0,
            human_percentage=85.0,
            classification='human',
            confidence='high',
        )

    def test_requires_auth(self):
        """Certificate creation should require authentication."""
        response = self.client.post(
            self.url,
            {'scan_id': str(self.scan.id)},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.reports.views.generate_certificate')
    def test_authenticated_user_can_create(self, mock_task):
        """Authenticated user should be able to create a certificate."""
        mock_task.delay.return_value.id = 'fake-cert-task'
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'scan_id': str(self.scan.id)},
            format='json',
        )
        self.assertIn(response.status_code, [
            status.HTTP_201_CREATED,
            status.HTTP_202_ACCEPTED,
            status.HTTP_200_OK,
        ])

    def test_returns_existing_certificate(self):
        """If certificate already exists, should return it instead of creating new."""
        Certificate.objects.create(
            user=self.user,
            scan=self.scan,
            hash='existing-cert-hash',
            ai_score=15.0,
            authorship_confidence=90.0,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'scan_id': str(self.scan.id)},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should not create a duplicate
        self.assertEqual(Certificate.objects.filter(scan=self.scan, user=self.user).count(), 1)
