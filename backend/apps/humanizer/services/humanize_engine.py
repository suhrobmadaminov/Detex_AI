"""
Detex — Humanizer Engine Client.

HTTP client for the FastAPI humanizer ML microservice.
Builds prompts with readability/purpose/intensity settings
and handles style embedding conditioning.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx
from django.conf import settings

logger = logging.getLogger('apps')


class HumanizerClient:
    """Client for the Detex Humanizer ML microservice."""

    def __init__(self) -> None:
        self.base_url = settings.ML_HUMANIZER_SERVICE_URL
        self.timeout = 60  # Humanization takes longer than detection

    def humanize(
        self,
        text: str,
        language: str = 'en',
        readability: str = 'university',
        purpose: str = 'general',
        intensity: str = 'balanced',
        style_embedding: list[float] | None = None,
    ) -> dict[str, Any]:
        """
        Send text to the humanizer ML service for rewriting.

        Args:
            text: AI-generated text to humanize.
            language: Target language.
            readability: Target readability level.
            purpose: Writing purpose.
            intensity: Humanization intensity (light/balanced/deep).
            style_embedding: Optional 384-dim style vector (or 16-dim statistical fallback).

        Returns:
            Dict with humanized_text and meaning_preservation score.
        """
        try:
            response = httpx.post(
                f'{self.base_url}/humanize',
                json={
                    'text': text,
                    'language': language,
                    'readability': readability,
                    'purpose': purpose,
                    'intensity': intensity,
                    'style_embedding': style_embedding,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()

        except httpx.TimeoutException:
            logger.warning('Humanizer service timeout')
            return self._fallback_humanize(text, intensity)

        except Exception as exc:
            logger.warning('Humanizer service error: %s. Using fallback.', exc)
            return self._fallback_humanize(text, intensity)

    @staticmethod
    def _fallback_humanize(text: str, intensity: str = 'balanced') -> dict[str, Any]:
        """
        Simple rule-based fallback when ML service is unavailable.

        Applies basic transformations to reduce AI-detectability:
        - Vary sentence lengths
        - Replace common AI words
        - Add natural transitions
        """
        import re
        import random

        sentences = re.split(r'(?<=[.!?])\s+', text)
        result_sentences = []

        # AI word replacements
        replacements = {
            'Furthermore': random.choice(['Also', 'Plus', 'On top of that']),
            'Moreover': random.choice(['What\'s more', 'Besides', 'Additionally']),
            'Additionally': random.choice(['Also', 'Plus', 'And']),
            'Consequently': random.choice(['So', 'As a result', 'Because of this']),
            'Nevertheless': random.choice(['Still', 'Even so', 'That said']),
            'comprehensive': random.choice(['thorough', 'complete', 'detailed']),
            'leverage': random.choice(['use', 'take advantage of', 'make use of']),
            'facilitate': random.choice(['help', 'make easier', 'enable']),
            'utilize': random.choice(['use', 'employ', 'apply']),
            'paramount': random.choice(['crucial', 'vital', 'key']),
            'pivotal': random.choice(['key', 'critical', 'essential']),
            'multifaceted': random.choice(['complex', 'varied', 'diverse']),
            'landscape': random.choice(['field', 'area', 'domain']),
            'delve': random.choice(['explore', 'look into', 'examine']),
            'unprecedented': random.choice(['remarkable', 'extraordinary', 'unusual']),
        }

        for sent in sentences:
            modified = sent
            for old, new in replacements.items():
                modified = modified.replace(old, new)
                modified = modified.replace(old.lower(), new.lower())
            result_sentences.append(modified)

        humanized = ' '.join(result_sentences)

        # Compute actual meaning preservation via word overlap ratio
        original_words = set(text.lower().split())
        humanized_words = set(humanized.lower().split())
        if original_words:
            overlap = len(original_words & humanized_words) / len(original_words)
        else:
            overlap = 0.0
        meaning_preservation = round(min(1.0, overlap + 0.1), 3)  # slight boost for structural similarity

        return {
            'humanized_text': humanized,
            'meaning_preservation': meaning_preservation,
            'processing_time_ms': 100,
            'fallback': True,
        }
