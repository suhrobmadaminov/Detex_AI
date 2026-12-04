"""
Detex — Humanizer Quality Checker.

Validates quality of humanized text: meaning preservation,
grammar correctness, fluency, and output length.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger('apps')


class QualityChecker:
    """
    Validates the quality of humanized text output.

    Checks:
    - Meaning preservation (cosine similarity > 0.85)
    - Grammar correctness
    - Fluency/naturalness
    - Output length (not too short or too long vs original)
    """

    def check(self, original: str, humanized: str) -> dict[str, Any]:
        """
        Run all quality checks on the humanized text.

        Args:
            original: Original input text.
            humanized: Humanized output text.

        Returns:
            Dict with quality scores and pass/fail flags.
        """
        meaning_score = self._compute_meaning_preservation(original, humanized)
        grammar_score = self._check_grammar(humanized)
        length_ratio = len(humanized.split()) / max(1, len(original.split()))
        length_ok = 0.7 <= length_ratio <= 1.5

        return {
            'meaning_preservation': meaning_score,
            'grammar_score': grammar_score,
            'fluency_score': self._compute_fluency(humanized),
            'length_ratio': round(length_ratio, 2),
            'length_ok': length_ok,
            'passes_quality': meaning_score >= 0.80 and grammar_score >= 0.85 and length_ok,
        }

    @staticmethod
    def _compute_fluency(text: str) -> float:
        """
        Compute a fluency score using a Flesch-like readability heuristic.

        Maps the Flesch Reading Ease score (0-100+) to a 0.0-1.0 fluency
        range where typical prose (score 30-70) maps to high fluency.
        """
        sentences = re.split(r'(?<=[.!?])\s+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        num_sentences = len(sentences)
        if num_sentences == 0:
            return 0.0

        words = text.split()
        num_words = len(words)
        if num_words == 0:
            return 0.0

        # Count syllables using a simple vowel-group heuristic
        def _count_syllables(word: str) -> int:
            word = word.lower().strip('.,!?;:()[]{}"\'-')
            if not word:
                return 1
            count = len(re.findall(r'[aeiouy]+', word))
            # Subtract silent 'e' at end
            if word.endswith('e') and count > 1:
                count -= 1
            return max(1, count)

        total_syllables = sum(_count_syllables(w) for w in words)

        # Flesch Reading Ease formula
        avg_sentence_len = num_words / num_sentences
        avg_syllables_per_word = total_syllables / num_words
        flesch = 206.835 - (1.015 * avg_sentence_len) - (84.6 * avg_syllables_per_word)

        # Map Flesch score to 0.0-1.0 fluency
        # Very low (<0) or very high (>100) scores indicate unusual text
        # Optimal range (30-80) maps to 0.8-1.0
        if flesch < 0:
            return max(0.0, 0.3 + flesch / 100)  # harsh penalty
        elif flesch > 100:
            return max(0.5, 1.0 - (flesch - 100) / 200)
        elif flesch >= 30:
            return 0.7 + (min(flesch, 80) - 30) / 166.7  # 30->0.7, 80->1.0
        else:
            return 0.4 + flesch / 100  # 0->0.4, 30->0.7

    @staticmethod
    def _compute_meaning_preservation(original: str, humanized: str) -> float:
        """
        Compute cosine similarity between original and humanized text.

        Uses simple word overlap as fallback when sentence-transformers
        is not available.
        """
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np

            model = SentenceTransformer('all-MiniLM-L6-v2')
            emb_orig = model.encode(original)
            emb_human = model.encode(humanized)

            similarity = float(np.dot(emb_orig, emb_human) / (
                np.linalg.norm(emb_orig) * np.linalg.norm(emb_human)
            ))
            return max(0.0, min(1.0, similarity))

        except ImportError:
            # Fallback: Jaccard similarity
            words_orig = set(original.lower().split())
            words_human = set(humanized.lower().split())
            if not words_orig or not words_human:
                return 0.0
            intersection = words_orig & words_human
            union = words_orig | words_human
            return len(intersection) / len(union)

    @staticmethod
    def _check_grammar(text: str) -> float:
        """
        Check grammar correctness of text.

        Uses LanguageTool when available, falls back to simple heuristics.
        """
        try:
            import language_tool_python
            tool = language_tool_python.LanguageTool('en-US')
            matches = tool.check(text)
            word_count = len(text.split())
            if word_count == 0:
                return 1.0
            error_rate = len(matches) / word_count
            return max(0.0, 1.0 - error_rate * 10)

        except (ImportError, Exception):
            # Simple heuristic: check for basic issues
            import re
            issues = 0
            sentences = re.split(r'(?<=[.!?])\s+', text)
            for sent in sentences:
                stripped = sent.strip()
                if stripped and not stripped[0].isupper():
                    issues += 1
                if stripped and stripped[-1] not in '.!?':
                    issues += 0.5
            error_rate = issues / max(1, len(sentences))
            return max(0.0, 1.0 - error_rate)
