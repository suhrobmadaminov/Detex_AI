"""
Detex — Optimizer Readability Tests.

Tests for ReadabilityAnalyzer with known texts. Verifies Flesch-Kincaid,
Gunning Fog, and other readability scores are reasonable.
"""

from django.test import TestCase

from apps.optimizer.services.readability import ReadabilityAnalyzer, ReadabilityScores


class ReadabilityAnalyzerTests(TestCase):
    """Tests for the ReadabilityAnalyzer class."""

    def setUp(self):
        """Create an analyzer instance."""
        self.analyzer = ReadabilityAnalyzer()

    def test_simple_text_scores_low(self):
        """Simple text should have low grade level scores."""
        text = (
            "The cat sat on the mat. The dog ran in the park. "
            "Birds fly in the sky. Fish swim in the sea. "
            "The sun is warm. The rain is wet."
        )
        scores = self.analyzer.analyze(text)
        self.assertIsInstance(scores, ReadabilityScores)
        # Simple text should have low Flesch-Kincaid grade
        self.assertLess(scores.flesch_kincaid, 8.0)
        # Simple text should have high reading ease
        self.assertGreater(scores.flesch_reading_ease, 60.0)

    def test_complex_text_scores_high(self):
        """Complex academic text should have high grade level scores."""
        text = (
            "The epistemological implications of post-structuralist hermeneutics "
            "necessitate a comprehensive re-evaluation of phenomenological paradigms. "
            "Furthermore, the juxtaposition of deconstructionist methodologies with "
            "existentialist ontological frameworks reveals fundamental contradictions "
            "in contemporary philosophical discourse. The interdisciplinary synthesis "
            "of psychoanalytic and sociolinguistic perspectives illuminates the "
            "multifaceted nature of semiotic interpretation."
        )
        scores = self.analyzer.analyze(text)
        # Complex text should have higher grade level
        self.assertGreater(scores.flesch_kincaid, 10.0)
        # Complex text should have lower reading ease
        self.assertLess(scores.flesch_reading_ease, 40.0)

    def test_gunning_fog_reasonable_range(self):
        """Gunning Fog index should be within a reasonable range (0-25)."""
        text = (
            "This is a moderately difficult text. It contains some longer words "
            "and a few complex sentences. Nevertheless, it should be readable "
            "by most adults with a high school education."
        )
        scores = self.analyzer.analyze(text)
        self.assertGreater(scores.gunning_fog, 0.0)
        self.assertLess(scores.gunning_fog, 25.0)

    def test_flesch_kincaid_reasonable_range(self):
        """Flesch-Kincaid grade level should be within a reasonable range."""
        text = "This is a simple sentence. Here is another one. We write clearly."
        scores = self.analyzer.analyze(text)
        self.assertGreater(scores.flesch_kincaid, -5.0)
        self.assertLess(scores.flesch_kincaid, 25.0)

    def test_all_scores_computed(self):
        """All six readability formulas should produce non-zero scores."""
        text = (
            "The quick brown fox jumps over the lazy dog. "
            "A journey of a thousand miles begins with a single step. "
            "Knowledge is power. Experience is the best teacher."
        )
        scores = self.analyzer.analyze(text)
        # All scores should be computed (though some may be negative)
        self.assertIsNotNone(scores.flesch_kincaid)
        self.assertIsNotNone(scores.flesch_reading_ease)
        self.assertIsNotNone(scores.gunning_fog)
        self.assertIsNotNone(scores.coleman_liau)
        self.assertIsNotNone(scores.smog)
        self.assertIsNotNone(scores.ari)

    def test_grade_level_present(self):
        """Grade level description should be a non-empty string."""
        text = "This is a test sentence. Here is another sentence to analyze."
        scores = self.analyzer.analyze(text)
        self.assertTrue(len(scores.grade_level) > 0)

    def test_recommendations_generated(self):
        """Recommendations list should not be empty."""
        text = "This is a test. It has sentences. They are short."
        scores = self.analyzer.analyze(text)
        self.assertIsInstance(scores.recommendations, list)
        self.assertGreater(len(scores.recommendations), 0)

    def test_empty_text_handled(self):
        """Empty text should return 'Insufficient text' grade level."""
        scores = self.analyzer.analyze('')
        self.assertEqual(scores.grade_level, 'Insufficient text')

    def test_syllable_counting(self):
        """Syllable counting should return reasonable values."""
        self.assertEqual(self.analyzer._count_syllables('the'), 1)
        self.assertEqual(self.analyzer._count_syllables('beautiful'), 3)
        self.assertGreaterEqual(self.analyzer._count_syllables('university'), 4)
        self.assertEqual(self.analyzer._count_syllables('I'), 1)
