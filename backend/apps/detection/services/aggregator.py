"""
Detex — Score Aggregator Service.

Implements sliding window creation (Turnitin-style), sentence score aggregation,
and word-level highlighting based on AI vocabulary and attention weights.
"""

from __future__ import annotations

import logging
from typing import Any

from core.constants import AI_VOCABULARY_DATABASE

logger = logging.getLogger('apps')


class SentenceAggregator:
    """
    Aggregates per-window ML scores into per-sentence scores
    using weighted averaging (Turnitin sliding window approach).
    """

    @staticmethod
    def create_sliding_windows(
        sentences: list[str],
        window_size: int = 7,
        stride: int = 1,
    ) -> list[dict[str, Any]]:
        """
        Create overlapping windows of sentences for sliding window inference.

        Each window contains `window_size` consecutive sentences with `stride` overlap.

        Args:
            sentences: List of sentence strings.
            window_size: Number of sentences per window.
            stride: Number of sentences to advance between windows.

        Returns:
            List of window dicts with text, indices, and positions.
        """
        windows = []
        num_sentences = len(sentences)

        if num_sentences == 0:
            return windows

        if num_sentences <= window_size:
            windows.append({
                'text': ' '.join(sentences),
                'start_idx': 0,
                'end_idx': num_sentences,
                'sentence_indices': list(range(num_sentences)),
            })
            return windows

        for i in range(0, max(1, num_sentences - window_size + 1), stride):
            end = min(i + window_size, num_sentences)
            window_sentences = sentences[i:end]
            windows.append({
                'text': ' '.join(window_sentences),
                'start_idx': i,
                'end_idx': end,
                'sentence_indices': list(range(i, end)),
            })

        return windows

    @staticmethod
    def aggregate_sentence_scores(
        sentences: list[str],
        windows: list[dict],
        window_scores: list[float],
    ) -> list[dict[str, Any]]:
        """
        Aggregate window-level scores into sentence-level scores.

        Uses weighted averaging where sentences in the center of a window
        receive higher weight (Turnitin approach).

        Args:
            sentences: Original sentence list.
            windows: Sliding window definitions.
            window_scores: AI probability score for each window.

        Returns:
            List of sentence score dicts with text, index, score, and label.
        """
        sentence_score_accumulator: dict[int, list[tuple[float, float]]] = {
            i: [] for i in range(len(sentences))
        }

        for window, score in zip(windows, window_scores):
            center = (window['start_idx'] + window['end_idx']) / 2
            for sent_idx in window['sentence_indices']:
                distance_from_center = abs(sent_idx - center)
                weight = 1.0 / (1.0 + distance_from_center * 0.2)
                sentence_score_accumulator[sent_idx].append((score, weight))

        sentence_scores = []
        for i, sentence in enumerate(sentences):
            if sentence_score_accumulator[i]:
                weighted_sum = sum(s * w for s, w in sentence_score_accumulator[i])
                weight_sum = sum(w for _, w in sentence_score_accumulator[i])
                avg_score = weighted_sum / weight_sum
            else:
                avg_score = 0.0

            from core.constants import CLASSIFICATION_THRESHOLDS
            if avg_score < CLASSIFICATION_THRESHOLDS['human_max']:
                label = 'human'
            elif avg_score >= CLASSIFICATION_THRESHOLDS['mixed_max']:
                label = 'ai'
            else:
                label = 'mixed'

            sentence_scores.append({
                'text': sentence,
                'index': i,
                'score': round(avg_score, 4),
                'label': label,
            })

        return sentence_scores

    @staticmethod
    def compute_word_highlights(
        sentences: list[str],
        sentence_scores: list[dict],
        language: str = 'en',
    ) -> list[dict[str, Any]]:
        """
        Compute word-level AI probability highlights.

        Uses AI vocabulary database and sentence context to identify
        words that are characteristic of AI-generated text.

        Args:
            sentences: Original sentence list.
            sentence_scores: Per-sentence score dicts.
            language: Detected language code.

        Returns:
            List of word highlight dicts with word, position, and reason.
        """
        ai_vocab = AI_VOCABULARY_DATABASE.get(language, AI_VOCABULARY_DATABASE.get('en', set()))
        highlights = []

        for sent in sentence_scores:
            if sent['score'] < 0.3:
                continue

            words = sent['text'].split()
            for word_idx, word in enumerate(words):
                clean_word = word.lower().strip('.,!?;:()[]{}"\'-')
                ai_prob = 0.0

                # AI vocabulary check
                if clean_word in ai_vocab:
                    ai_prob += 0.3

                # Sentence context contribution
                ai_prob += sent['score'] * 0.2

                # Position-based heuristic (transition words at sentence start)
                if word_idx == 0 and clean_word in {
                    'furthermore', 'moreover', 'additionally', 'consequently',
                    'nevertheless', 'nonetheless', 'henceforth', 'thereby',
                    'безусловно', 'следовательно', 'кроме того',
                }:
                    ai_prob += 0.2

                if ai_prob > 0.4:
                    reason = 'ai_vocabulary' if clean_word in ai_vocab else 'contextual'
                    highlights.append({
                        'word': word,
                        'sentence_index': sent['index'],
                        'word_index': word_idx,
                        'ai_probability': round(min(1.0, ai_prob), 3),
                        'reason': reason,
                    })

        return highlights

    @staticmethod
    def compute_document_score(sentence_scores: list[dict]) -> float:
        """
        Compute overall document AI score from sentence scores.

        Uses weighted average where longer sentences contribute more.
        """
        if not sentence_scores:
            return 0.0

        total_weight = 0.0
        weighted_sum = 0.0

        for sent in sentence_scores:
            word_count = len(sent['text'].split())
            weight = max(1, word_count)
            weighted_sum += sent['score'] * weight
            total_weight += weight

        return weighted_sum / total_weight if total_weight > 0 else 0.0
