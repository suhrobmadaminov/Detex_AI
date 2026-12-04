"""
Detex — Detection Model Tests.

Tests for Scan, ScanResult, and ScanBatch model creation and behavior.
"""

from django.test import TestCase

from apps.accounts.models import User
from apps.detection.models import Scan, ScanBatch, ScanResult


class ScanModelTests(TestCase):
    """Tests for the Scan model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='scanner@example.com',
            password='Pass1234!',
        )

    def test_create_scan(self):
        """A scan should be created with default values."""
        scan = Scan.objects.create(
            user=self.user,
            text='This is a test text for AI detection analysis.',
            scan_type='text',
        )
        self.assertEqual(scan.status, 'pending')
        self.assertEqual(scan.scan_type, 'text')
        self.assertEqual(scan.user, self.user)
        self.assertIsNotNone(scan.id)
        self.assertIsNotNone(scan.created_at)

    def test_scan_status_transition_to_processing(self):
        """Scan status should be updatable to processing."""
        scan = Scan.objects.create(
            user=self.user,
            text='Test text content.',
            scan_type='text',
            status='pending',
        )
        scan.status = 'processing'
        scan.save(update_fields=['status'])
        scan.refresh_from_db()
        self.assertEqual(scan.status, 'processing')

    def test_scan_status_transition_to_completed(self):
        """Scan status should be updatable to completed."""
        scan = Scan.objects.create(
            user=self.user,
            text='Test text content.',
            scan_type='text',
            status='processing',
        )
        scan.status = 'completed'
        scan.save(update_fields=['status'])
        scan.refresh_from_db()
        self.assertEqual(scan.status, 'completed')

    def test_scan_status_transition_to_failed(self):
        """Scan status should be updatable to failed with error message."""
        scan = Scan.objects.create(
            user=self.user,
            text='Test text content.',
            scan_type='text',
            status='processing',
        )
        scan.status = 'failed'
        scan.error_message = 'Pipeline error'
        scan.save(update_fields=['status', 'error_message'])
        scan.refresh_from_db()
        self.assertEqual(scan.status, 'failed')
        self.assertEqual(scan.error_message, 'Pipeline error')

    def test_scan_str(self):
        """String representation should include scan type and status."""
        scan = Scan.objects.create(
            user=self.user,
            text='Test.',
            scan_type='text',
        )
        self.assertIn('text', str(scan))
        self.assertIn('pending', str(scan))


class ScanResultModelTests(TestCase):
    """Tests for the ScanResult model."""

    def setUp(self):
        """Create a test user and scan."""
        self.user = User.objects.create_user(
            email='result@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='Test text for result.',
            scan_type='text',
            status='completed',
        )

    def test_create_scan_result(self):
        """A ScanResult should be created and linked to a Scan."""
        result = ScanResult.objects.create(
            scan=self.scan,
            ai_percentage=75.5,
            human_percentage=24.5,
            classification='ai',
            confidence='high',
            raw_score=0.755,
            calibrated_score=0.76,
        )
        self.assertEqual(result.scan, self.scan)
        self.assertEqual(result.ai_percentage, 75.5)
        self.assertEqual(result.classification, 'ai')
        self.assertEqual(result.confidence, 'high')

    def test_scan_result_relationship(self):
        """Scan should be accessible via its related result."""
        ScanResult.objects.create(
            scan=self.scan,
            ai_percentage=50.0,
            human_percentage=50.0,
            classification='mixed',
            confidence='medium',
        )
        self.assertEqual(self.scan.result.ai_percentage, 50.0)


class ScanBatchModelTests(TestCase):
    """Tests for the ScanBatch model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='batch@example.com',
            password='Pass1234!',
        )

    def test_create_scan_batch(self):
        """A ScanBatch should be created with default values."""
        batch = ScanBatch.objects.create(
            user=self.user,
            name='Test Batch',
            total_scans=5,
        )
        self.assertEqual(batch.status, 'pending')
        self.assertEqual(batch.total_scans, 5)
        self.assertEqual(batch.completed_scans, 0)
        self.assertEqual(batch.failed_scans, 0)

    def test_batch_scan_relationship(self):
        """Scans should be linkable to a batch."""
        batch = ScanBatch.objects.create(
            user=self.user,
            total_scans=1,
        )
        scan = Scan.objects.create(
            user=self.user,
            text='Batch scan text.',
            scan_type='text',
            batch=batch,
        )
        self.assertEqual(scan.batch, batch)
        self.assertIn(scan, batch.scans.all())
