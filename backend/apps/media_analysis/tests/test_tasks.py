"""
Detex — Media Analysis Task Tests.

Tests for analyze tasks with mocked analyzers.
"""

from unittest.mock import MagicMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.accounts.models import User
from apps.media_analysis.models import MediaScan, MediaScanResult


class AnalyzeVideoTaskTests(TestCase):
    """Tests for the analyze_video_task."""

    def setUp(self):
        """Create a test user and media scan."""
        self.user = User.objects.create_user(
            email='vtask@example.com',
            password='Pass1234!',
        )
        fake_file = SimpleUploadedFile('test.mp4', b'fakevideo', content_type='video/mp4')
        self.scan = MediaScan.objects.create(
            user=self.user,
            media_type='video',
            file=fake_file,
            status='pending',
        )

    @patch('apps.media_analysis.tasks.VideoAnalyzer')
    def test_successful_analysis_creates_result(self, MockAnalyzer):
        """Successful video analysis should create a MediaScanResult."""
        from apps.media_analysis.tasks import analyze_video_task

        mock_analyzer = MockAnalyzer.return_value
        mock_analyzer.analyze.return_value = {
            'ai_probability': 80.0,
            'frames': [
                {'frame_number': 0, 'timestamp_seconds': 0.0, 'ai_probability': 80.0},
            ],
            'details': {'model': 'vit-forge-v1'},
            'duration_seconds': 30.0,
        }

        result = analyze_video_task(str(self.scan.id))

        self.assertEqual(result['classification'], 'synthetic')
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')
        self.assertTrue(MediaScanResult.objects.filter(media_scan=self.scan).exists())

    def test_nonexistent_scan_returns_error(self):
        """Task with nonexistent scan ID should return error."""
        from apps.media_analysis.tasks import analyze_video_task

        result = analyze_video_task('00000000-0000-0000-0000-000000000000')
        self.assertIn('error', result)


class AnalyzeImageTaskTests(TestCase):
    """Tests for the analyze_image_task."""

    def setUp(self):
        """Create a test user and media scan."""
        self.user = User.objects.create_user(
            email='itask@example.com',
            password='Pass1234!',
        )
        fake_file = SimpleUploadedFile('test.jpg', b'fakeimage', content_type='image/jpeg')
        self.scan = MediaScan.objects.create(
            user=self.user,
            media_type='image',
            file=fake_file,
            status='pending',
        )

    @patch('apps.media_analysis.tasks.ImageAnalyzer')
    def test_successful_analysis(self, MockAnalyzer):
        """Successful image analysis should create result and update status."""
        from apps.media_analysis.tasks import analyze_image_task

        mock_analyzer = MockAnalyzer.return_value
        mock_analyzer.analyze.return_value = {
            'ai_probability': 10.0,
            'details': {'model': 'vit-detect-v1'},
        }

        result = analyze_image_task(str(self.scan.id))

        self.assertEqual(result['classification'], 'real')
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')


class AnalyzeAudioTaskTests(TestCase):
    """Tests for the analyze_audio_task."""

    def setUp(self):
        """Create a test user and media scan."""
        self.user = User.objects.create_user(
            email='atask@example.com',
            password='Pass1234!',
        )
        fake_file = SimpleUploadedFile('test.wav', b'fakeaudio', content_type='audio/wav')
        self.scan = MediaScan.objects.create(
            user=self.user,
            media_type='audio',
            file=fake_file,
            status='pending',
        )

    @patch('apps.media_analysis.tasks.AudioAnalyzer')
    def test_successful_analysis(self, MockAnalyzer):
        """Successful audio analysis should create result."""
        from apps.media_analysis.tasks import analyze_audio_task

        mock_analyzer = MockAnalyzer.return_value
        mock_analyzer.analyze.return_value = {
            'ai_probability': 45.0,
            'segments': [],
            'details': {},
            'duration_seconds': 60.0,
        }

        result = analyze_audio_task(str(self.scan.id))

        self.assertEqual(result['classification'], 'uncertain')
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')
