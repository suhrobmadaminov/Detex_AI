"""
Detex — Humanizer Task Tests.

Tests for run_humanize_pipeline with mocked humanizer client.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.humanizer.models import HumanizeRequest, HumanizeResult


@override_settings(
    DETEX_HUMANIZER_MAX_ITERATIONS=3,
    DETEX_HUMANIZER_TARGET_SCORE=0.2,
)
class RunHumanizePipelineTests(TestCase):
    """Tests for the run_humanize_pipeline Celery task."""

    def setUp(self):
        """Create a test user and humanize request."""
        self.user = User.objects.create_user(
            email='hpipeline@example.com',
            password='Pass1234!',
        )
        self.req = HumanizeRequest.objects.create(
            user=self.user,
            original_text='This AI-generated text needs humanization for better reading.',
            word_count=9,
            status='pending',
        )

    @patch('apps.humanizer.tasks.SelfDetector')
    @patch('apps.humanizer.tasks.QualityChecker')
    @patch('apps.humanizer.tasks.HumanizerClient')
    def test_successful_pipeline_creates_result(self, MockClient, MockQuality, MockDetector):
        """Successful pipeline should create a HumanizeResult."""
        from apps.humanizer.tasks import run_humanize_pipeline

        # Mock humanizer client
        mock_client = MockClient.return_value
        mock_client.humanize.return_value = {
            'humanized_text': 'The text has been humanized naturally.',
            'meaning_preservation': 0.92,
        }

        # Mock self detector
        mock_detector = MockDetector.return_value
        mock_detector.detect.side_effect = [85.0, 15.0]  # before, after

        # Mock quality checker
        mock_quality = MockQuality.return_value
        mock_quality.check.return_value = {
            'grammar_score': 0.95,
            'meaning_preservation': 0.92,
        }

        result = run_humanize_pipeline(str(self.req.id))

        self.assertEqual(result['ai_score_before'], 85.0)
        self.assertLessEqual(result['ai_score_after'], 20.0)

        # Verify request status
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, 'completed')

        # Verify result created
        self.assertTrue(HumanizeResult.objects.filter(request=self.req).exists())
        hr = HumanizeResult.objects.get(request=self.req)
        self.assertEqual(hr.ai_score_before, 85.0)

    @patch('apps.humanizer.tasks.SelfDetector')
    @patch('apps.humanizer.tasks.QualityChecker')
    @patch('apps.humanizer.tasks.HumanizerClient')
    def test_pipeline_sets_processing_status(self, MockClient, MockQuality, MockDetector):
        """Pipeline should set status to 'processing' at the start."""
        from apps.humanizer.tasks import run_humanize_pipeline

        statuses_during_run = []

        original_humanize = MagicMock(return_value={
            'humanized_text': 'Humanized.',
            'meaning_preservation': 0.9,
        })

        def capture_status(*args, **kwargs):
            self.req.refresh_from_db()
            statuses_during_run.append(self.req.status)
            return original_humanize(*args, **kwargs)

        mock_client = MockClient.return_value
        mock_client.humanize.side_effect = capture_status

        mock_detector = MockDetector.return_value
        mock_detector.detect.side_effect = [80.0, 10.0]

        mock_quality = MockQuality.return_value
        mock_quality.check.return_value = {'grammar_score': 0.9}

        run_humanize_pipeline(str(self.req.id))
        self.assertIn('processing', statuses_during_run)

    def test_pipeline_with_nonexistent_request(self):
        """Pipeline should handle nonexistent request gracefully."""
        from apps.humanizer.tasks import run_humanize_pipeline

        result = run_humanize_pipeline('00000000-0000-0000-0000-000000000000')
        self.assertIn('error', result)
