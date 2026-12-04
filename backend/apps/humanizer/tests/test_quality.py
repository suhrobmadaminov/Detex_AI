"""
Detex — Humanizer Quality Check Tests.

Tests for QualityChecker meaning preservation, grammar check, and length ratio.
"""

from django.test import TestCase

from apps.humanizer.services.quality_check import QualityChecker


class QualityCheckerTests(TestCase):
    """Tests for the QualityChecker class."""

    def setUp(self):
        """Create a QualityChecker instance."""
        self.checker = QualityChecker()

    def test_meaning_preservation_identical_text(self):
        """Identical texts should have perfect or near-perfect meaning preservation."""
        original = "The quick brown fox jumps over the lazy dog."
        result = self.checker.check(original, original)
        self.assertGreater(result['meaning_preservation'], 0.9)

    def test_meaning_preservation_similar_text(self):
        """Similar texts should have high meaning preservation."""
        original = "The quick brown fox jumps over the lazy dog near the river."
        humanized = "A fast brown fox leaps over the lazy dog by the river."
        result = self.checker.check(original, humanized)
        # Using Jaccard fallback, similar texts should still have decent overlap
        self.assertGreater(result['meaning_preservation'], 0.3)

    def test_meaning_preservation_unrelated_text(self):
        """Completely unrelated texts should have low meaning preservation."""
        original = "The quick brown fox jumps over the lazy dog."
        humanized = "Quantum mechanics describes nature at the smallest scales."
        result = self.checker.check(original, humanized)
        self.assertLess(result['meaning_preservation'], 0.3)

    def test_grammar_check_returns_score(self):
        """Grammar check should return a score between 0 and 1."""
        text = "This is a well-written sentence. It follows grammar rules properly."
        result = self.checker.check(text, text)
        self.assertGreaterEqual(result['grammar_score'], 0.0)
        self.assertLessEqual(result['grammar_score'], 1.0)

    def test_grammar_check_good_text_scores_high(self):
        """Well-written text should receive a high grammar score."""
        original = "This is correct text."
        humanized = "This is also correct text. It follows all rules."
        result = self.checker.check(original, humanized)
        self.assertGreater(result['grammar_score'], 0.5)

    def test_length_ratio_similar_lengths(self):
        """Text with similar length should have acceptable length ratio."""
        original = "This is a test sentence with several words in it."
        humanized = "Here is a test sentence containing several words."
        result = self.checker.check(original, humanized)
        self.assertTrue(result['length_ok'])
        self.assertGreaterEqual(result['length_ratio'], 0.7)
        self.assertLessEqual(result['length_ratio'], 1.5)

    def test_length_ratio_too_short(self):
        """Very short humanized text should fail length check."""
        original = "This is a sentence with many words that should not be shortened too much."
        humanized = "Short."
        result = self.checker.check(original, humanized)
        self.assertFalse(result['length_ok'])

    def test_length_ratio_too_long(self):
        """Very long humanized text should fail length check."""
        original = "Short text."
        humanized = (
            "This is a much much longer text that goes on and on with many extra words "
            "added to make it significantly longer than the original."
        )
        result = self.checker.check(original, humanized)
        self.assertFalse(result['length_ok'])

    def test_quality_check_result_keys(self):
        """Quality check result should contain all expected keys."""
        result = self.checker.check("Original text here.", "Humanized text here.")
        self.assertIn('meaning_preservation', result)
        self.assertIn('grammar_score', result)
        self.assertIn('fluency_score', result)
        self.assertIn('length_ratio', result)
        self.assertIn('length_ok', result)
        self.assertIn('passes_quality', result)
