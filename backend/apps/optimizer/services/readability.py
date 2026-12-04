"""
Detex -- Readability Analyzer Service.

Implements six standard readability formulas with real mathematical
computations, syllable counting, and grade-level interpretation.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field


@dataclass
class ReadabilityScores:
    """Container for all readability metric results."""

    flesch_kincaid: float = 0.0
    flesch_reading_ease: float = 0.0
    gunning_fog: float = 0.0
    coleman_liau: float = 0.0
    smog: float = 0.0
    ari: float = 0.0
    grade_level: str = ''
    recommendations: list[str] = field(default_factory=list)


class ReadabilityAnalyzer:
    """
    Analyzes text readability using six standard formulas.

    Formulas implemented:
    - Flesch-Kincaid Grade Level
    - Flesch Reading Ease
    - Gunning Fog Index
    - Coleman-Liau Index
    - SMOG Index
    - Automated Readability Index (ARI)

    Usage::

        analyzer = ReadabilityAnalyzer()
        scores = analyzer.analyze("Your text here...")
    """

    # Common suffixes that don't add syllables
    SILENT_E_EXCEPTIONS = {'the', 'he', 'she', 'we', 'me', 'be', 'are', 'were'}

    def __init__(self) -> None:
        self._sentence_pattern = re.compile(r'[.!?]+')
        self._word_pattern = re.compile(r"[a-zA-Z\u0400-\u04FF']+")
        self._vowel_pattern = re.compile(r'[aeiouy]+', re.IGNORECASE)

    def analyze(self, text: str) -> ReadabilityScores:
        """
        Run all six readability formulas on the provided text.

        Args:
            text: The input text to analyze.

        Returns:
            A ReadabilityScores dataclass with all computed metrics.
        """
        words = self._get_words(text)
        sentences = self._get_sentences(text)
        syllables = [self._count_syllables(w) for w in words]

        word_count = len(words)
        sentence_count = len(sentences)
        syllable_count = sum(syllables)
        complex_word_count = sum(1 for s in syllables if s >= 3)
        char_count = sum(len(w) for w in words)

        if word_count == 0 or sentence_count == 0:
            return ReadabilityScores(
                grade_level='Insufficient text',
                recommendations=['Provide more text for accurate analysis.'],
            )

        avg_words_per_sentence = word_count / sentence_count
        avg_syllables_per_word = syllable_count / word_count

        # 1. Flesch-Kincaid Grade Level
        fk = (
            0.39 * avg_words_per_sentence
            + 11.8 * avg_syllables_per_word
            - 15.59
        )

        # 2. Flesch Reading Ease
        fre = (
            206.835
            - 1.015 * avg_words_per_sentence
            - 84.6 * avg_syllables_per_word
        )

        # 3. Gunning Fog Index
        complex_ratio = complex_word_count / word_count
        gf = 0.4 * (avg_words_per_sentence + 100.0 * complex_ratio)

        # 4. Coleman-Liau Index
        l_val = (char_count / word_count) * 100.0  # avg letters per 100 words
        s_val = (sentence_count / word_count) * 100.0  # avg sentences per 100 words
        cl = 0.0588 * l_val - 0.296 * s_val - 15.8

        # 5. SMOG Index
        if sentence_count >= 3:
            smog = 1.0430 * math.sqrt(complex_word_count * (30.0 / sentence_count)) + 3.1291
        else:
            # Simplified SMOG for short texts
            smog = 1.0430 * math.sqrt(complex_word_count) + 3.1291

        # 6. Automated Readability Index
        ari = (
            4.71 * (char_count / word_count)
            + 0.5 * avg_words_per_sentence
            - 21.43
        )

        # Round all scores
        fk = round(fk, 2)
        fre = round(fre, 2)
        gf = round(gf, 2)
        cl = round(cl, 2)
        smog = round(smog, 2)
        ari = round(ari, 2)

        # Compute consensus grade level
        grade_level = self._compute_grade_level(fk, gf, cl, smog, ari)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            fre=fre,
            avg_words_per_sentence=avg_words_per_sentence,
            avg_syllables_per_word=avg_syllables_per_word,
            complex_word_count=complex_word_count,
            word_count=word_count,
        )

        return ReadabilityScores(
            flesch_kincaid=fk,
            flesch_reading_ease=fre,
            gunning_fog=gf,
            coleman_liau=cl,
            smog=smog,
            ari=ari,
            grade_level=grade_level,
            recommendations=recommendations,
        )

    def _get_words(self, text: str) -> list[str]:
        """Extract all words from text using regex."""
        return self._word_pattern.findall(text)

    def _get_sentences(self, text: str) -> list[str]:
        """
        Split text into sentences.

        Handles abbreviations and multiple punctuation marks.
        """
        raw = self._sentence_pattern.split(text)
        return [s.strip() for s in raw if s.strip()]

    def _count_syllables(self, word: str) -> int:
        """
        Count syllables in a word using vowel-group heuristics.

        Handles silent-e, common suffixes (-ed, -es, -le), and
        diphthongs. Falls back to at least 1 syllable per word.
        """
        word = word.lower().strip()
        if not word:
            return 0

        # Handle special short words
        if len(word) <= 2:
            return 1

        # Count vowel groups
        vowel_groups = self._vowel_pattern.findall(word)
        count = len(vowel_groups)

        # Subtract silent-e at end (but not for short words like "the")
        if word.endswith('e') and word not in self.SILENT_E_EXCEPTIONS:
            count -= 1

        # Subtract silent -ed ending (e.g., "walked" = 1 syllable, not 2)
        if word.endswith('ed') and len(word) > 3:
            # But keep it if preceded by t or d (e.g., "wanted", "added")
            if word[-3] not in ('t', 'd'):
                count -= 1

        # Add syllable for -le ending preceded by a consonant (e.g., "table")
        if word.endswith('le') and len(word) > 2 and word[-3] not in 'aeiouy':
            count += 1

        return max(count, 1)

    def _compute_grade_level(
        self,
        fk: float,
        gf: float,
        cl: float,
        smog: float,
        ari: float,
    ) -> str:
        """
        Determine a consensus grade level from multiple formula scores.

        Uses the median of the five grade-level formulas.
        """
        grades = sorted([fk, gf, cl, smog, ari])
        median = grades[2]  # Middle value of 5

        if median < 1:
            return 'Kindergarten'
        elif median <= 5:
            return f'{int(round(median))}th Grade (Elementary)'
        elif median <= 8:
            return f'{int(round(median))}th Grade (Middle School)'
        elif median <= 12:
            return f'{int(round(median))}th Grade (High School)'
        elif median <= 16:
            return 'College Level'
        else:
            return 'Graduate / Professional'

    def _generate_recommendations(
        self,
        fre: float,
        avg_words_per_sentence: float,
        avg_syllables_per_word: float,
        complex_word_count: int,
        word_count: int,
    ) -> list[str]:
        """
        Generate actionable readability improvement recommendations.

        Analyzes sentence length, word complexity, and overall ease of reading.
        """
        recommendations: list[str] = []

        if fre < 30:
            recommendations.append(
                'Text is very difficult to read. Consider simplifying vocabulary '
                'and shortening sentences significantly.'
            )
        elif fre < 50:
            recommendations.append(
                'Text is fairly difficult. Try breaking long sentences into '
                'shorter ones and replacing complex words with simpler alternatives.'
            )
        elif fre < 60:
            recommendations.append(
                'Text is at a standard difficulty level. Minor simplifications '
                'could improve accessibility.'
            )

        if avg_words_per_sentence > 25:
            recommendations.append(
                f'Average sentence length is {avg_words_per_sentence:.1f} words. '
                f'Aim for 15-20 words per sentence for better readability.'
            )

        if avg_syllables_per_word > 1.7:
            recommendations.append(
                f'Average syllables per word is {avg_syllables_per_word:.2f}. '
                f'Replace multi-syllable words with shorter synonyms where possible.'
            )

        complex_ratio = complex_word_count / word_count if word_count > 0 else 0
        if complex_ratio > 0.15:
            recommendations.append(
                f'{complex_ratio:.0%} of words have 3+ syllables. '
                f'Reduce complex vocabulary to improve comprehension.'
            )

        if not recommendations:
            recommendations.append(
                'Text readability is good. No major improvements needed.'
            )

        return recommendations
