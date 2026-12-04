"""
Detex — Detection Aggregator Tests.

Tests for SentenceAggregator: sliding windows, sentence score aggregation,
and word highlight computation.
"""

from django.test import TestCase

from apps.detection.services.aggregator import SentenceAggregator


class CreateSlidingWindowsTests(TestCase):
    """Tests for SentenceAggregator.create_sliding_windows()."""

    def test_fewer_sentences_than_window_size(self):
        """With fewer sentences than window_size, should return one window."""
        sentences = ['Sentence one.', 'Sentence two.', 'Sentence three.']
        windows = SentenceAggregator.create_sliding_windows(sentences, window_size=7)
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]['start_idx'], 0)
        self.assertEqual(windows[0]['end_idx'], 3)
        self.assertEqual(windows[0]['sentence_indices'], [0, 1, 2])

    def test_exact_window_size(self):
        """With exactly window_size sentences, should return one window."""
        sentences = [f'Sentence {i}.' for i in range(7)]
        windows = SentenceAggregator.create_sliding_windows(sentences, window_size=7)
        self.assertEqual(len(windows), 1)
        self.assertEqual(len(windows[0]['sentence_indices']), 7)

    def test_more_sentences_create_multiple_windows(self):
        """More sentences than window_size should produce multiple windows."""
        sentences = [f'Sentence {i}.' for i in range(10)]
        windows = SentenceAggregator.create_sliding_windows(
            sentences, window_size=5, stride=1,
        )
        self.assertGreater(len(windows), 1)
        # Each window should have at most 5 sentences
        for w in windows:
            self.assertLessEqual(len(w['sentence_indices']), 5)

    def test_custom_stride(self):
        """Stride parameter should control window overlap."""
        sentences = [f'Sentence {i}.' for i in range(10)]
        windows_s1 = SentenceAggregator.create_sliding_windows(
            sentences, window_size=5, stride=1,
        )
        windows_s3 = SentenceAggregator.create_sliding_windows(
            sentences, window_size=5, stride=3,
        )
        # Larger stride means fewer windows
        self.assertGreater(len(windows_s1), len(windows_s3))

    def test_single_sentence(self):
        """A single sentence should return one window."""
        windows = SentenceAggregator.create_sliding_windows(['Single.'])
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]['sentence_indices'], [0])

    def test_window_text_is_joined(self):
        """Window text should be sentences joined by spaces."""
        sentences = ['Hello world.', 'Goodbye world.']
        windows = SentenceAggregator.create_sliding_windows(sentences, window_size=7)
        self.assertEqual(windows[0]['text'], 'Hello world. Goodbye world.')


class AggregateSentenceScoresTests(TestCase):
    """Tests for SentenceAggregator.aggregate_sentence_scores()."""

    def test_basic_aggregation(self):
        """Sentence scores should be computed from window scores."""
        sentences = ['First sentence.', 'Second sentence.', 'Third sentence.']
        windows = SentenceAggregator.create_sliding_windows(sentences, window_size=7)
        window_scores = [0.8]

        scores = SentenceAggregator.aggregate_sentence_scores(
            sentences, windows, window_scores,
        )
        self.assertEqual(len(scores), 3)
        for s in scores:
            self.assertIn('text', s)
            self.assertIn('index', s)
            self.assertIn('score', s)
            self.assertIn('label', s)

    def test_high_score_labeled_ai(self):
        """Sentences with score > 0.7 should be labeled 'ai'."""
        sentences = ['AI text.']
        windows = [{'text': 'AI text.', 'start_idx': 0, 'end_idx': 1, 'sentence_indices': [0]}]
        scores = SentenceAggregator.aggregate_sentence_scores(
            sentences, windows, [0.9],
        )
        self.assertEqual(scores[0]['label'], 'ai')

    def test_low_score_labeled_human(self):
        """Sentences with score < 0.4 should be labeled 'human'."""
        sentences = ['Human text.']
        windows = [{'text': 'Human text.', 'start_idx': 0, 'end_idx': 1, 'sentence_indices': [0]}]
        scores = SentenceAggregator.aggregate_sentence_scores(
            sentences, windows, [0.2],
        )
        self.assertEqual(scores[0]['label'], 'human')

    def test_middle_score_labeled_mixed(self):
        """Sentences with score between 0.4 and 0.7 should be labeled 'mixed'."""
        sentences = ['Mixed text.']
        windows = [{'text': 'Mixed text.', 'start_idx': 0, 'end_idx': 1, 'sentence_indices': [0]}]
        scores = SentenceAggregator.aggregate_sentence_scores(
            sentences, windows, [0.5],
        )
        self.assertEqual(scores[0]['label'], 'mixed')


class ComputeWordHighlightsTests(TestCase):
    """Tests for SentenceAggregator.compute_word_highlights()."""

    def test_no_highlights_for_low_score_sentences(self):
        """Sentences with low AI scores should produce no highlights."""
        sentences = ['This is a normal human text.']
        sentence_scores = [{'text': sentences[0], 'index': 0, 'score': 0.1, 'label': 'human'}]
        highlights = SentenceAggregator.compute_word_highlights(
            sentences, sentence_scores, 'en',
        )
        self.assertEqual(len(highlights), 0)

    def test_ai_vocabulary_words_highlighted(self):
        """Words from the AI vocabulary database should be highlighted in high-score sentences."""
        sentences = ['Furthermore the comprehensive landscape is paramount.']
        sentence_scores = [{'text': sentences[0], 'index': 0, 'score': 0.9, 'label': 'ai'}]
        highlights = SentenceAggregator.compute_word_highlights(
            sentences, sentence_scores, 'en',
        )
        highlighted_words = [h['word'].lower().strip('.,') for h in highlights]
        # At least some AI vocabulary words should be highlighted
        self.assertTrue(len(highlights) > 0)

    def test_highlights_include_required_fields(self):
        """Each highlight should have word, sentence_index, word_index, ai_probability, reason."""
        sentences = ['Furthermore the delve landscape.']
        sentence_scores = [{'text': sentences[0], 'index': 0, 'score': 0.9, 'label': 'ai'}]
        highlights = SentenceAggregator.compute_word_highlights(
            sentences, sentence_scores, 'en',
        )
        if highlights:
            h = highlights[0]
            self.assertIn('word', h)
            self.assertIn('sentence_index', h)
            self.assertIn('word_index', h)
            self.assertIn('ai_probability', h)
            self.assertIn('reason', h)
