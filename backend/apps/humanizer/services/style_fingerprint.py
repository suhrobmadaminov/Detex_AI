"""
Detex — Style Fingerprint Service.

Analyzes user's writing style from text samples to create
a style profile for personalized humanization.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

logger = logging.getLogger('apps')


class StyleFingerprintService:
    """
    Extracts a writing style profile from user-provided text samples.

    Analyzes lexical, syntactic, and tonal characteristics
    to create a fingerprint used for conditioned humanization.
    """

    @staticmethod
    def analyze_style(texts: list[str]) -> dict[str, Any]:
        """
        Analyze writing style from a list of text samples.

        Args:
            texts: List of 1-10 text samples from the user.

        Returns:
            Dict with all style metrics for StyleFingerprint model.
        """
        all_sentences: list[str] = []
        all_words: list[str] = []

        for text in texts:
            sentences = re.split(r'(?<=[.!?])\s+', text)
            all_sentences.extend([s.strip() for s in sentences if s.strip()])
            all_words.extend(text.split())

        if not all_sentences or not all_words:
            return StyleFingerprintService._empty_profile()

        # Sentence length metrics
        sentence_lengths = [len(s.split()) for s in all_sentences]
        avg_sentence_length = sum(sentence_lengths) / len(sentence_lengths)
        sentence_length_std = (
            math.sqrt(sum((l - avg_sentence_length) ** 2 for l in sentence_lengths) / len(sentence_lengths))
            if len(sentence_lengths) > 1 else 0.0
        )

        # Vocabulary metrics
        total_words = len(all_words)
        unique_words = len(set(w.lower() for w in all_words))
        vocabulary_richness = unique_words / total_words if total_words > 0 else 0.0

        avg_word_length = sum(len(w) for w in all_words) / total_words if total_words > 0 else 0.0

        # Transition words
        transition_words = [
            'however', 'therefore', 'moreover', 'furthermore', 'additionally',
            'nevertheless', 'consequently', 'meanwhile', 'similarly', 'likewise',
            'although', 'despite', 'whereas', 'thus', 'hence',
            'однако', 'поэтому', 'кроме того', 'тем не менее', 'следовательно',
            'также', 'впрочем', 'тогда как', 'в то время как',
            'shuning uchun', 'biroq', 'bundan tashqari', 'shuningdek',
        ]
        word_lower = [w.lower().strip('.,!?;:()') for w in all_words]
        found_transitions: dict[str, int] = {}
        for tw in transition_words:
            count = word_lower.count(tw)
            if count > 0:
                found_transitions[tw] = count

        favorite_transitions = sorted(found_transitions, key=found_transitions.get, reverse=True)[:10]

        # Formality level (0=informal, 1=formal)
        formal_indicators = sum(1 for w in word_lower if w in {
            'therefore', 'furthermore', 'consequently', 'nevertheless',
            'aforementioned', 'herein', 'whereas', 'notwithstanding',
            'следовательно', 'вышеупомянутый', 'нижеследующий',
        })
        informal_indicators = sum(1 for w in word_lower if w in {
            'yeah', 'gonna', 'wanna', 'kinda', 'like', 'basically',
            'ну', 'типа', 'короче', 'вообще',
        })
        total_indicators = formal_indicators + informal_indicators
        formality_level = (
            formal_indicators / total_indicators
            if total_indicators > 0
            else 0.5
        )

        # Passive voice ratio (simple heuristic)
        passive_patterns = re.findall(
            r'\b(?:is|are|was|were|been|being|be)\s+\w+ed\b',
            ' '.join(texts).lower(),
        )
        passive_voice_ratio = len(passive_patterns) / max(1, len(all_sentences))

        # Style embedding (placeholder — requires Sentence-BERT)
        style_embedding = StyleFingerprintService._compute_style_embedding(texts)

        return {
            'avg_sentence_length': round(avg_sentence_length, 1),
            'sentence_length_std': round(sentence_length_std, 1),
            'vocabulary_richness': round(vocabulary_richness, 4),
            'avg_word_length': round(avg_word_length, 2),
            'favorite_transitions': favorite_transitions,
            'formality_level': round(formality_level, 2),
            'passive_voice_ratio': round(passive_voice_ratio, 3),
            'style_embedding': style_embedding,
        }

    _embedding_model = None

    @classmethod
    def _get_embedding_model(cls):
        """Lazy-load the sentence transformer model (cached)."""
        if cls._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                cls._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            except ImportError:
                logger.warning(
                    'sentence-transformers package not installed. '
                    'Install it with: pip install sentence-transformers'
                )
                cls._embedding_model = False  # sentinel — don't retry
        return cls._embedding_model if cls._embedding_model is not False else None

    @staticmethod
    def _compute_style_embedding(texts: list[str]) -> list[float]:
        """
        Compute 384-dim style embedding using Sentence-BERT.

        Falls back to a statistical feature vector if sentence-transformers
        is not available, ensuring the style fingerprint always has data.
        """
        model = StyleFingerprintService._get_embedding_model()
        if model is not None:
            try:
                import numpy as np
                embeddings = model.encode(texts)
                avg_embedding = np.mean(embeddings, axis=0)
                return avg_embedding.tolist()
            except Exception as exc:
                logger.warning('Style embedding computation failed: %s', exc)

        # Fallback: generate a deterministic statistical feature vector
        # based on text characteristics (not as good as SBERT but not empty)
        combined = ' '.join(texts)
        words = combined.lower().split()
        if not words:
            return []

        total = len(words)
        unique = len(set(words))
        avg_len = sum(len(w) for w in words) / total
        sentences = re.split(r'(?<=[.!?])\s+', combined)
        avg_sent_len = sum(len(s.split()) for s in sentences) / max(1, len(sentences))

        # Create a small deterministic feature vector (16 dims)
        features = [
            unique / total,                              # vocabulary richness
            avg_len / 10.0,                              # normalized avg word length
            avg_sent_len / 30.0,                         # normalized avg sentence length
            len(sentences) / max(1, total) * 10,         # sentence density
            sum(1 for w in words if len(w) > 8) / total, # long word ratio
            sum(1 for w in words if len(w) < 4) / total, # short word ratio
            sum(1 for c in combined if c == ',') / max(1, len(sentences)),  # comma frequency
            sum(1 for c in combined if c in '!?') / max(1, len(sentences)), # emphasis frequency
        ]
        # Pad to 16 dimensions with derived features
        features.extend([
            features[0] * features[2],  # richness × sentence length interaction
            features[1] * features[3],  # word length × density interaction
            1.0 - features[4],          # inverse long word ratio
            1.0 - features[5],          # inverse short word ratio
            abs(features[0] - 0.5),     # distance from average richness
            abs(features[2] - 0.5),     # distance from average sentence length
            features[6] * features[7],  # punctuation interaction
            sum(features[:8]) / 8,      # mean of base features
        ])

        return [round(f, 6) for f in features]

    @staticmethod
    def _empty_profile() -> dict[str, Any]:
        """Return an empty style profile."""
        return {
            'avg_sentence_length': 0.0,
            'sentence_length_std': 0.0,
            'vocabulary_richness': 0.0,
            'avg_word_length': 0.0,
            'favorite_transitions': [],
            'formality_level': 0.5,
            'passive_voice_ratio': 0.0,
            'style_embedding': [],
        }
