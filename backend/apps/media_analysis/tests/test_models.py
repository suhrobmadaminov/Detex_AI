"""
Detex — Media Analysis Model Tests.

Tests for MediaScan, MediaScanResult, and VideoFrameAnalysis creation.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.accounts.models import User
from apps.media_analysis.models import MediaScan, MediaScanResult, VideoFrameAnalysis


class MediaScanModelTests(TestCase):
    """Tests for the MediaScan model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='media@example.com',
            password='Pass1234!',
        )

    def test_create_media_scan(self):
        """A MediaScan should be created with default values."""
        fake_file = SimpleUploadedFile('test.mp4', b'fake video content', content_type='video/mp4')
        scan = MediaScan.objects.create(
            user=self.user,
            media_type='video',
            file=fake_file,
            original_filename='test.mp4',
            file_size=1024,
        )
        self.assertEqual(scan.status, 'pending')
        self.assertEqual(scan.media_type, 'video')
        self.assertEqual(scan.user, self.user)
        self.assertIsNotNone(scan.id)

    def test_media_scan_str(self):
        """String representation should include media type and status."""
        fake_file = SimpleUploadedFile('test.jpg', b'fake image', content_type='image/jpeg')
        scan = MediaScan.objects.create(
            user=self.user,
            media_type='image',
            file=fake_file,
        )
        self.assertIn('image', str(scan))
        self.assertIn('pending', str(scan))

    def test_media_scan_status_transition(self):
        """MediaScan status should be updatable through pipeline stages."""
        fake_file = SimpleUploadedFile('test.wav', b'fake audio', content_type='audio/wav')
        scan = MediaScan.objects.create(
            user=self.user,
            media_type='audio',
            file=fake_file,
        )
        scan.status = 'processing'
        scan.save(update_fields=['status'])
        scan.refresh_from_db()
        self.assertEqual(scan.status, 'processing')


class MediaScanResultModelTests(TestCase):
    """Tests for the MediaScanResult model."""

    def setUp(self):
        """Create a test user and media scan."""
        self.user = User.objects.create_user(
            email='mresult@example.com',
            password='Pass1234!',
        )
        fake_file = SimpleUploadedFile('test.jpg', b'content', content_type='image/jpeg')
        self.scan = MediaScan.objects.create(
            user=self.user,
            media_type='image',
            file=fake_file,
            status='completed',
        )

    def test_create_media_scan_result(self):
        """A MediaScanResult should be created and linked to a scan."""
        result = MediaScanResult.objects.create(
            media_scan=self.scan,
            ai_probability=80.5,
            is_synthetic=True,
            classification='synthetic',
            confidence='high',
        )
        self.assertEqual(result.media_scan, self.scan)
        self.assertEqual(result.ai_probability, 80.5)
        self.assertTrue(result.is_synthetic)
        self.assertEqual(result.classification, 'synthetic')

    def test_result_relationship(self):
        """Scan should be accessible via its related result."""
        MediaScanResult.objects.create(
            media_scan=self.scan,
            ai_probability=30.0,
            classification='uncertain',
        )
        self.assertEqual(self.scan.result.ai_probability, 30.0)


class VideoFrameAnalysisModelTests(TestCase):
    """Tests for the VideoFrameAnalysis model."""

    def setUp(self):
        """Create a test media scan."""
        self.user = User.objects.create_user(
            email='frame@example.com',
            password='Pass1234!',
        )
        fake_file = SimpleUploadedFile('test.mp4', b'content', content_type='video/mp4')
        self.scan = MediaScan.objects.create(
            user=self.user,
            media_type='video',
            file=fake_file,
        )

    def test_create_video_frame_analysis(self):
        """A VideoFrameAnalysis should be created for a video scan."""
        frame = VideoFrameAnalysis.objects.create(
            media_scan=self.scan,
            frame_number=1,
            timestamp_seconds=0.5,
            ai_probability=65.0,
            face_detected=True,
            details={'model_score': 0.65},
        )
        self.assertEqual(frame.media_scan, self.scan)
        self.assertEqual(frame.frame_number, 1)
        self.assertEqual(frame.ai_probability, 65.0)
        self.assertTrue(frame.face_detected)

    def test_multiple_frames(self):
        """Multiple frames should be linkable to a single scan."""
        for i in range(5):
            VideoFrameAnalysis.objects.create(
                media_scan=self.scan,
                frame_number=i,
                timestamp_seconds=i * 1.0,
                ai_probability=50.0 + i * 5,
            )
        self.assertEqual(self.scan.frame_analyses.count(), 5)
