"""
Detex ML — Layer 3: Supervised Transformer Classifier.

XLM-RoBERTa based binary classifier for AI vs human text detection.
Processes sliding windows and returns per-window AI probability scores.
"""

from __future__ import annotations

import concurrent.futures
import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


class XLMRobertaClassifier:
    """
    Supervised AI text classifier using XLM-RoBERTa.

    Fine-tuned on AI-generated vs human-written text pairs.
    Supports multilingual input (English, Russian, Uzbek).

    For MVP, uses a base model with simple classification head.
    In production, this will be fine-tuned on the Detex training dataset.
    """

    # Timeout in seconds for a single model.forward() call
    FORWARD_TIMEOUT: int = 30

    def __init__(self, model_name: str = 'xlm-roberta-base', device: str = 'cpu') -> None:
        self.device = device
        self.model = None
        self.tokenizer = None
        self._model_name = model_name
        self._is_loaded = False

    def load(self) -> None:
        """Load model and tokenizer."""
        try:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            logger.info('Loading classifier model: %s', self._model_name)
            self.tokenizer = AutoTokenizer.from_pretrained(self._model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(
                self._model_name,
                num_labels=2,
                ignore_mismatched_sizes=True,
            )
            self.model.to(self.device)
            self.model.eval()
            self._is_loaded = True
            logger.info('Classifier model loaded successfully')
        except Exception as exc:
            logger.warning('Failed to load classifier model: %s. Using fallback.', exc)
            self._is_loaded = False

    def predict_windows(self, windows: list[dict], language: str = 'en') -> list[float]:
        """
        Predict AI probability for each sliding window.

        Args:
            windows: List of window dicts with 'text' key.
            language: Language code for language-specific adjustments.

        Returns:
            List of AI probability scores (0-1) for each window.
        """
        if not self._is_loaded or self.model is None:
            return self._fallback_predict(windows)

        import torch

        scores = []
        for idx, window in enumerate(windows):
            try:
                text = window.get('text', '')
                if not text.strip():
                    scores.append(0.5)
                    continue

                inputs = self.tokenizer(
                    text,
                    return_tensors='pt',
                    truncation=True,
                    max_length=512,
                    padding='max_length',
                ).to(self.device)

                # Run forward pass with a timeout to prevent hangs
                def _forward() -> float:
                    with torch.no_grad():
                        outputs = self.model(**inputs)
                        logits = outputs.logits
                        probs = torch.softmax(logits, dim=-1)
                        return probs[0][1].item()

                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(_forward)
                    ai_prob = future.result(timeout=self.FORWARD_TIMEOUT)

                scores.append(round(ai_prob, 4))

            except concurrent.futures.TimeoutError:
                logger.warning(
                    'Classifier forward() timed out for window %d (limit=%ds). Using fallback.',
                    idx, self.FORWARD_TIMEOUT,
                )
                scores.append(self._fallback_predict([window])[0])
            except Exception as exc:
                logger.error('Classifier prediction failed for window %d: %s', idx, exc)
                scores.append(self._fallback_predict([window])[0])

        return scores

    @staticmethod
    def _fallback_predict(windows: list[dict]) -> list[float]:
        """
        Simple heuristic-based fallback when model isn't available.

        Uses basic text statistics as a rough AI probability estimate.
        """
        scores = []
        for window in windows:
            text = window.get('text', '')
            words = text.split()
            if not words:
                scores.append(0.5)
                continue

            # Simple heuristics
            avg_word_len = sum(len(w) for w in words) / len(words)
            unique_ratio = len(set(w.lower() for w in words)) / len(words)
            avg_sent_len = len(words)

            # AI text tends to have: longer words, lower unique ratio, longer sentences
            ai_signals = 0.0
            if avg_word_len > 5.5:
                ai_signals += 0.2
            if unique_ratio < 0.6:
                ai_signals += 0.2
            if avg_sent_len > 25:
                ai_signals += 0.1

            scores.append(min(1.0, 0.3 + ai_signals))

        return scores
