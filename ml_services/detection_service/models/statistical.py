"""
Detex ML — Layer 1: Statistical Analysis Models.

CPU-based perplexity and burstiness computation using a small GPT-2 model.
"""

from __future__ import annotations

import logging
import math

import numpy as np

logger = logging.getLogger(__name__)


class PerplexityCalculator:
    """
    Computes perplexity of text using a small causal language model.

    Perplexity measures how "surprised" a language model is by the text.
    AI-generated text typically has lower perplexity than human text.
    """

    def __init__(self, model_name: str = 'distilgpt2', device: str = 'cpu') -> None:
        self.device = device
        self.model = None
        self.tokenizer = None
        self._model_name = model_name

    def load(self) -> None:
        """Load the model and tokenizer."""
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch

            logger.info('Loading perplexity model: %s', self._model_name)
            self.tokenizer = AutoTokenizer.from_pretrained(self._model_name)
            self.model = AutoModelForCausalLM.from_pretrained(self._model_name)
            self.model.to(self.device)
            self.model.eval()

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            logger.info('Perplexity model loaded successfully')
        except Exception as exc:
            logger.warning('Failed to load perplexity model: %s. Using fallback.', exc)

    def compute_perplexity(self, text: str) -> float:
        """Compute perplexity of the given text."""
        if self.model is None or self.tokenizer is None:
            return self._fallback_perplexity(text)

        try:
            import torch

            encodings = self.tokenizer(
                text,
                return_tensors='pt',
                truncation=True,
                max_length=1024,
            ).to(self.device)

            with torch.no_grad():
                outputs = self.model(**encodings, labels=encodings['input_ids'])
                loss = outputs.loss

            return torch.exp(loss).item()
        except Exception:
            return self._fallback_perplexity(text)

    @staticmethod
    def _fallback_perplexity(text: str) -> float:
        """Simple entropy-based perplexity estimate when model isn't available."""
        words = text.lower().split()
        if not words:
            return 0.0

        word_freq: dict[str, int] = {}
        for w in words:
            word_freq[w] = word_freq.get(w, 0) + 1

        total = len(words)
        entropy = -sum(
            (count / total) * math.log2(count / total)
            for count in word_freq.values()
        )

        return 2 ** entropy


class BurstinessCalculator:
    """Computes burstiness metrics for text analysis."""

    @staticmethod
    def compute(sentence_perplexities: list[float], sentence_lengths: list[int]) -> dict:
        """
        Compute composite burstiness metrics.

        Returns dict with perplexity_std, sentence_length_std, and overall score.
        """
        result = {
            'perplexity_std': 0.0,
            'sentence_length_std': 0.0,
            'score': 0.0,
        }

        if len(sentence_perplexities) >= 2:
            valid_ppls = [p for p in sentence_perplexities if p > 0]
            if valid_ppls:
                result['perplexity_std'] = float(np.std(valid_ppls))

        if len(sentence_lengths) >= 2:
            result['sentence_length_std'] = float(np.std(sentence_lengths))

        # Normalize to 0-1 score (higher = more human-like)
        ppl_norm = min(1.0, result['perplexity_std'] / 50.0)
        len_norm = min(1.0, result['sentence_length_std'] / 12.0)
        result['score'] = 0.6 * ppl_norm + 0.4 * len_norm

        return result
