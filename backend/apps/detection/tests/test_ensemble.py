"""
Detex — Detection Ensemble Tests.

Tests for DetectionEnsemble.run() with mocked ML services.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings


MOCK_WEIGHTS = {
    'statistical': 0.3,
    'binoculars': 0.0,
    'classifier': 0.4,
    'paraphrase': 0.0,
    'internet_search': 0.0,
}


@override_settings(DETEX_DETECTION_WEIGHTS=MOCK_WEIGHTS)
class DetectionEnsembleTests(TestCase):
    """Tests for the DetectionEnsemble class."""

    @patch('apps.detection.services.ensemble.MLServiceClient')
    @patch('apps.detection.services.ensemble.StatisticalAnalyzer')
    def test_run_returns_expected_structure(self, MockStat, MockML):
        """Ensemble run should return a dict with all expected keys."""
        from apps.detection.services.ensemble import DetectionEnsemble

        # Mock statistical analyzer
        mock_stat_instance = MockStat.return_value
        mock_stat_instance.analyze.return_value = {
            'ai_probability': 0.7,
            'details': {'perplexity': 45.2},
        }

        # Mock ML client
        mock_ml_instance = MockML.return_value
        mock_ml_instance.predict_classifier.return_value = {
            'window_scores': [0.8, 0.75, 0.85],
        }

        ensemble = DetectionEnsemble()
        result = ensemble.run(
            text='This is a test text for AI detection.',
            sentences=['This is a test text.', 'For AI detection.', 'Another sentence.'],
            language='en',
        )

        self.assertIn('ai_percentage', result)
        self.assertIn('human_percentage', result)
        self.assertIn('classification', result)
        self.assertIn('confidence', result)
        self.assertIn('sentence_scores', result)
        self.assertIn('word_highlights', result)
        self.assertIn('layer_details', result)
        self.assertIn('processing_time_ms', result)

    @patch('apps.detection.services.ensemble.MLServiceClient')
    @patch('apps.detection.services.ensemble.StatisticalAnalyzer')
    def test_layer_aggregation(self, MockStat, MockML):
        """Layer scores should be aggregated using weights."""
        from apps.detection.services.ensemble import DetectionEnsemble

        mock_stat_instance = MockStat.return_value
        mock_stat_instance.analyze.return_value = {
            'ai_probability': 0.8,
            'details': {},
        }

        mock_ml_instance = MockML.return_value
        mock_ml_instance.predict_classifier.return_value = {
            'window_scores': [0.9],
        }

        ensemble = DetectionEnsemble()
        result = ensemble.run(
            text='Test text.',
            sentences=['Test text.'],
            language='en',
        )

        # Both layers should contribute to the result
        self.assertIn('statistical', result['layer_details'])
        self.assertIn('classifier', result['layer_details'])

    @patch('apps.detection.services.ensemble.MLServiceClient')
    @patch('apps.detection.services.ensemble.StatisticalAnalyzer')
    def test_progress_callback_called(self, MockStat, MockML):
        """Progress callback should be called for each active layer."""
        from apps.detection.services.ensemble import DetectionEnsemble

        mock_stat_instance = MockStat.return_value
        mock_stat_instance.analyze.return_value = {
            'ai_probability': 0.5,
            'details': {},
        }
        mock_ml_instance = MockML.return_value
        mock_ml_instance.predict_classifier.return_value = {
            'window_scores': [0.5],
        }

        callback = MagicMock()
        ensemble = DetectionEnsemble()
        ensemble.run(
            text='Test.',
            sentences=['Test.'],
            language='en',
            progress_callback=callback,
        )

        self.assertTrue(callback.called)
        self.assertGreaterEqual(callback.call_count, 2)

    @patch('apps.detection.services.ensemble.MLServiceClient')
    @patch('apps.detection.services.ensemble.StatisticalAnalyzer')
    def test_ml_fallback_on_failure(self, MockStat, MockML):
        """If ML service fails, ensemble should use statistical fallback."""
        from apps.detection.services.ensemble import DetectionEnsemble

        mock_stat_instance = MockStat.return_value
        mock_stat_instance.analyze.return_value = {
            'ai_probability': 0.6,
            'details': {},
        }
        mock_ml_instance = MockML.return_value
        mock_ml_instance.predict_classifier.side_effect = ConnectionError('ML down')

        ensemble = DetectionEnsemble()
        result = ensemble.run(
            text='Test text.',
            sentences=['Test text.'],
            language='en',
        )

        # Should still return a valid result
        self.assertIn('ai_percentage', result)
        self.assertIn('classification', result)
