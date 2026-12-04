"""
Detex — Detection Task Tests.

Tests for run_detection_pipeline with mocked ensemble.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase

from apps.accounts.models import User
from apps.detection.models import Scan, ScanResult


class RunDetectionPipelineTests(TestCase):
    """Tests for the run_detection_pipeline Celery task."""

    def setUp(self):
        """Create a test user and scan."""
        self.user = User.objects.create_user(
            email='pipeline@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='This is a test text that is long enough for the detection pipeline to process properly.',
            scan_type='text',
            status='pending',
            word_count=15,
            character_count=80,
        )

    @patch('apps.detection.tasks.get_channel_layer', return_value=None)
    @patch('apps.detection.tasks.DetectionEnsemble')
    @patch('apps.detection.tasks.TextPreprocessor')
    def test_successful_pipeline_creates_result(self, MockPreprocessor, MockEnsemble, _):
        """Successful pipeline should create a ScanResult and set status to completed."""
        from apps.detection.tasks import run_detection_pipeline

        # Mock preprocessor
        mock_pp = MockPreprocessor.return_value
        mock_pp.preprocess.return_value = {
            'text': 'preprocessed text',
            'sentences': ['preprocessed text.'],
            'word_count': 2,
            'character_count': 18,
            'sentence_count': 1,
            'language': 'en',
        }

        # Mock ensemble
        mock_ensemble = MockEnsemble.return_value
        mock_ensemble.run.return_value = {
            'ai_percentage': 72.5,
            'human_percentage': 27.5,
            'classification': 'ai',
            'confidence': 'high',
            'raw_score': 0.725,
            'calibrated_score': 0.73,
            'sentence_scores': [{'text': 'test', 'index': 0, 'score': 0.7, 'label': 'ai'}],
            'word_highlights': [],
            'layer_details': {},
            'processing_time_ms': 150,
        }

        result = run_detection_pipeline(str(self.scan.id), 'auto')

        # Verify result
        self.assertEqual(result['classification'], 'ai')
        self.assertEqual(result['ai_percentage'], 72.5)

        # Verify scan status
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')

        # Verify ScanResult created
        self.assertTrue(ScanResult.objects.filter(scan=self.scan).exists())
        scan_result = ScanResult.objects.get(scan=self.scan)
        self.assertEqual(scan_result.ai_percentage, 72.5)
        self.assertEqual(scan_result.classification, 'ai')

    @patch('apps.detection.tasks.get_channel_layer', return_value=None)
    @patch('apps.detection.tasks.DetectionEnsemble')
    @patch('apps.detection.tasks.TextPreprocessor')
    def test_pipeline_sets_processing_status(self, MockPreprocessor, MockEnsemble, _):
        """Pipeline should transition scan to 'processing' before running ensemble."""
        from apps.detection.tasks import run_detection_pipeline

        original_preprocess = MagicMock()

        def capture_status(*args, **kwargs):
            """Check scan status during preprocessing."""
            self.scan.refresh_from_db()
            self.assertEqual(self.scan.status, 'processing')
            return {
                'text': 'text',
                'sentences': ['text.'],
                'word_count': 1,
                'character_count': 5,
                'sentence_count': 1,
                'language': 'en',
            }

        mock_pp = MockPreprocessor.return_value
        mock_pp.preprocess.side_effect = capture_status

        mock_ensemble = MockEnsemble.return_value
        mock_ensemble.run.return_value = {
            'ai_percentage': 50.0,
            'human_percentage': 50.0,
            'classification': 'mixed',
            'confidence': 'medium',
            'raw_score': 0.5,
            'calibrated_score': 0.5,
            'sentence_scores': [],
            'word_highlights': [],
            'layer_details': {},
            'processing_time_ms': 100,
        }

        run_detection_pipeline(str(self.scan.id), 'auto')

    def test_pipeline_with_nonexistent_scan(self):
        """Pipeline should handle nonexistent scan gracefully."""
        from apps.detection.tasks import run_detection_pipeline

        result = run_detection_pipeline('00000000-0000-0000-0000-000000000000', 'auto')
        self.assertIn('error', result)
