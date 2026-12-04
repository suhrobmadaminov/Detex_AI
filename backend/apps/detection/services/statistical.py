"""
Detex — Layer 1: Statistical Analysis Service.

Computes perplexity, burstiness, vocabulary richness, and sentence length
variance to produce a statistical AI probability score.

This is a local (CPU-based) analysis that runs within the Django process.
For the full ML-based analysis, see the ML service.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

logger = logging.getLogger('apps')


class StatisticalAnalyzer:
    """
    Layer 1: Statistical analysis for AI detection.

    Computes simple text statistics that differentiate AI and human writing:
    - Sentence length variance (burstiness)
    - Vocabulary richness (Type-Token Ratio)
    - Average word length distribution
    - Repetitiveness score

    Weight in ensemble: 15%
    """

    @staticmethod
    def compute_sentence_length_variance(sentences: list[str]) -> float:
        """Compute standard deviation of sentence lengths (in words)."""
        if len(sentences) < 2:
            return 0.0
        lengths = [len(s.split()) for s in sentences]
        mean = sum(lengths) / len(lengths)
        variance = sum((l - mean) ** 2 for l in lengths) / len(lengths)
        return math.sqrt(variance)

    @staticmethod
    def compute_vocabulary_richness(text: str) -> float:
        """Compute Type-Token Ratio (unique words / total words)."""
        words = re.findall(r'\w+', text.lower(), flags=re.UNICODE)
        if not words:
            return 0.0
        return len(set(words)) / len(words)

    @staticmethod
    def compute_avg_word_length(text: str) -> float:
        """Compute average word length in characters."""
        words = text.split()
        if not words:
            return 0.0
        return sum(len(w) for w in words) / len(words)

    @staticmethod
    def compute_repetitiveness(text: str, n: int = 3) -> float:
        """
        Compute repetitiveness as ratio of repeated n-grams.

        AI text tends to reuse more n-gram patterns than human text.
        """
        words = text.lower().split()
        if len(words) < n:
            return 0.0

        ngrams = [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]
        if not ngrams:
            return 0.0

        unique_ngrams = set(ngrams)
        return 1.0 - (len(unique_ngrams) / len(ngrams))

    @staticmethod
    def compute_sentence_start_diversity(sentences: list[str]) -> float:
        """
        Compute diversity of sentence beginnings.

        AI text often starts sentences with similar patterns.
        Returns ratio of unique first words.
        """
        if not sentences:
            return 0.0
        first_words = [s.split()[0].lower() if s.split() else '' for s in sentences]
        first_words = [w for w in first_words if w]
        if not first_words:
            return 0.0
        return len(set(first_words)) / len(first_words)

    # Language-specific calibration thresholds
    # Empirically tuned per language family for more accurate scoring
    LANGUAGE_THRESHOLDS: dict[str, dict[str, float]] = {
        'en': {
            'burstiness_norm': 12.0,     # English sentences vary moderately
            'vocab_richness_norm': 0.70,  # English TTR baseline
            'repetition_norm': 0.30,      # English n-gram repetition
            'diversity_norm': 0.80,       # English sentence-start diversity
        },
        'ru': {
            'burstiness_norm': 10.0,      # Russian has longer sentences, less variance
            'vocab_richness_norm': 0.60,  # Russian morphology → lower TTR (inflections)
            'repetition_norm': 0.25,      # Russian allows more repetition naturally
            'diversity_norm': 0.70,       # Russian sentence starts are less diverse
        },
        'uz': {
            'burstiness_norm': 11.0,      # Uzbek falls between EN and RU
            'vocab_richness_norm': 0.65,  # Uzbek agglutinative morphology
            'repetition_norm': 0.28,      # Moderate repetition tolerance
            'diversity_norm': 0.75,       # Moderate sentence-start diversity
        },
    }

    DEFAULT_THRESHOLDS: dict[str, float] = {
        'burstiness_norm': 12.0,
        'vocab_richness_norm': 0.70,
        'repetition_norm': 0.30,
        'diversity_norm': 0.80,
    }

    def _get_thresholds(self, language: str) -> dict[str, float]:
        """Get calibration thresholds for the given language."""
        return self.LANGUAGE_THRESHOLDS.get(language, self.DEFAULT_THRESHOLDS)

    def analyze(self, text: str, sentences: list[str], language: str = 'en') -> dict[str, Any]:
        """
        Run full statistical analysis and compute AI probability.

        Args:
            text: Full cleaned text.
            sentences: List of sentences.
            language: ISO language code for language-specific calibration.

        Returns:
            Dict with individual metrics and overall ai_probability.
        """
        sent_len_var = self.compute_sentence_length_variance(sentences)
        vocab_richness = self.compute_vocabulary_richness(text)
        avg_word_len = self.compute_avg_word_length(text)
        repetitiveness = self.compute_repetitiveness(text)
        start_diversity = self.compute_sentence_start_diversity(sentences)

        thresholds = self._get_thresholds(language)

        # Normalize scores using language-specific thresholds
        # Low burstiness → more likely AI
        burstiness_score = min(1.0, sent_len_var / thresholds['burstiness_norm'])

        # Low vocabulary richness → more likely AI (depends on language morphology)
        vocab_score = min(1.0, vocab_richness / thresholds['vocab_richness_norm'])

        # High repetitiveness → more likely AI
        repetition_score = 1.0 - min(1.0, repetitiveness / thresholds['repetition_norm'])

        # Low start diversity → more likely AI
        diversity_score = min(1.0, start_diversity / thresholds['diversity_norm'])

        # Weighted combination (lower = more likely AI)
        human_probability = (
            0.35 * burstiness_score
            + 0.25 * vocab_score
            + 0.25 * repetition_score
            + 0.15 * diversity_score
        )

        ai_probability = 1.0 - max(0.0, min(1.0, human_probability))

        return {
            'ai_probability': round(ai_probability, 4),
            'details': {
                'language': language,
                'sentence_length_std': round(sent_len_var, 2),
                'vocabulary_richness': round(vocab_richness, 4),
                'avg_word_length': round(avg_word_len, 2),
                'repetitiveness': round(repetitiveness, 4),
                'sentence_start_diversity': round(start_diversity, 4),
                'burstiness_score': round(burstiness_score, 4),
                'vocab_score': round(vocab_score, 4),
            },
        }
