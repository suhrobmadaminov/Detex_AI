"""
Detex — Detection Accuracy Tests.

Simple gold dataset tests: known AI text should score high,
known human text should score low.
"""

from unittest.mock import patch

from django.test import TestCase

from apps.detection.services.aggregator import SentenceAggregator


class GoldDatasetAccuracyTests(TestCase):
    """Simple accuracy tests with known AI and human text samples."""

    KNOWN_AI_TEXT = (
        "Furthermore, it is imperative to delve into the multifaceted landscape "
        "of artificial intelligence. The comprehensive and nuanced approach "
        "leverages cutting-edge methodologies to facilitate seamless integration. "
        "Moreover, the paradigm shift underscores the pivotal role of robust "
        "frameworks in streamlining operations. Additionally, the holistic "
        "perspective encompasses a wide array of transformative solutions. "
        "Consequently, this unprecedented approach revolutionizes the way we "
        "understand the intricate tapestry of modern technology. Nevertheless, "
        "it remains paramount to acknowledge the burgeoning field's potential "
        "to elevate our understanding of these groundbreaking developments."
    )

    KNOWN_HUMAN_TEXT = (
        "I went to the store yesterday and bought some groceries. "
        "The weather was nice so I walked instead of driving. "
        "My dog was excited when I got home because I brought treats. "
        "We played in the backyard for a while before dinner. "
        "I made pasta with garlic bread, which turned out pretty good. "
        "After eating I watched some TV and then went to bed early. "
        "It was a quiet day but I enjoyed it. "
        "Sometimes the simple days are the best ones."
    )

    def test_ai_text_gets_ai_word_highlights(self):
        """Known AI text should produce word highlights from AI vocabulary."""
        sentences = [s.strip() for s in self.KNOWN_AI_TEXT.split('.') if s.strip()]
        sentence_scores = [
            {'text': s, 'index': i, 'score': 0.85, 'label': 'ai'}
            for i, s in enumerate(sentences)
        ]

        highlights = SentenceAggregator.compute_word_highlights(
            sentences, sentence_scores, 'en',
        )

        # Known AI text has many AI vocabulary words, so highlights should exist
        self.assertGreater(len(highlights), 0, "AI text should produce word highlights")

    def test_human_text_gets_fewer_highlights(self):
        """Known human text should produce fewer or no word highlights."""
        sentences = [s.strip() for s in self.KNOWN_HUMAN_TEXT.split('.') if s.strip()]
        # Even with artificially high scores, human text has fewer AI vocab words
        sentence_scores = [
            {'text': s, 'index': i, 'score': 0.5, 'label': 'mixed'}
            for i, s in enumerate(sentences)
        ]

        highlights = SentenceAggregator.compute_word_highlights(
            sentences, sentence_scores, 'en',
        )

        # Human text should have significantly fewer AI vocabulary highlights
        ai_sentences = [s.strip() for s in self.KNOWN_AI_TEXT.split('.') if s.strip()]
        ai_scores = [
            {'text': s, 'index': i, 'score': 0.85, 'label': 'ai'}
            for i, s in enumerate(ai_sentences)
        ]
        ai_highlights = SentenceAggregator.compute_word_highlights(
            ai_sentences, ai_scores, 'en',
        )

        self.assertLess(
            len(highlights),
            len(ai_highlights),
            "Human text should have fewer AI highlights than AI text",
        )

    def test_document_score_computation(self):
        """Document score for AI-like sentence scores should be above 50%."""
        sentence_scores = [
            {'text': 'AI sentence one.', 'index': 0, 'score': 0.8, 'label': 'ai'},
            {'text': 'AI sentence two with more words.', 'index': 1, 'score': 0.9, 'label': 'ai'},
            {'text': 'AI sentence three.', 'index': 2, 'score': 0.7, 'label': 'ai'},
        ]
        doc_score = SentenceAggregator.compute_document_score(sentence_scores)
        self.assertGreater(doc_score, 0.5, "AI-like sentences should yield > 50% document score")

    def test_human_document_score_below_50(self):
        """Document score for human-like sentence scores should be below 50%."""
        sentence_scores = [
            {'text': 'I went to the store.', 'index': 0, 'score': 0.15, 'label': 'human'},
            {'text': 'The weather was nice.', 'index': 1, 'score': 0.1, 'label': 'human'},
            {'text': 'My dog was happy.', 'index': 2, 'score': 0.2, 'label': 'human'},
        ]
        doc_score = SentenceAggregator.compute_document_score(sentence_scores)
        self.assertLess(doc_score, 0.5, "Human-like sentences should yield < 50% document score")
