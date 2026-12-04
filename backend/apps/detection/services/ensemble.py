"""
Detex — Detection Ensemble Service.

Orchestrates the full 5-layer detection pipeline:
1. Statistical Analysis (local, CPU)
2. Binoculars Zero-Shot (ML service)
3. Supervised Classifier (ML service)
4. Paraphrase Detector (ML service, conditional)
5. Internet Text Search (Elasticsearch)

For MVP, only Layers 1 and 3 are active.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings

from .aggregator import SentenceAggregator
from .ml_client import MLServiceClient
from .postprocessor import OutputMapper
from .statistical import StatisticalAnalyzer

logger = logging.getLogger('apps')


class DetectionEnsemble:
    """
    Orchestrates the multi-layer AI detection pipeline.

    Runs all active layers, aggregates their scores using weighted voting,
    and produces a final calibrated result.
    """

    def __init__(self) -> None:
        self.statistical = StatisticalAnalyzer()
        self.ml_client = MLServiceClient()
        self.aggregator = SentenceAggregator()
        self.postprocessor = OutputMapper()
        self.weights = settings.DETEX_DETECTION_WEIGHTS

    def run(
        self,
        text: str,
        sentences: list[str],
        language: str = 'en',
        progress_callback: Any | None = None,
    ) -> dict[str, Any]:
        """
        Run the full detection pipeline.

        Args:
            text: Cleaned text content.
            sentences: List of sentences.
            language: Detected language code.
            progress_callback: Optional callable for progress updates.

        Returns:
            Complete detection result dict with scores, sentence analysis,
            word highlights, and layer details.
        """
        start_time = time.monotonic()
        layer_results: dict[str, dict] = {}

        # ─── Layer 1: Statistical Analysis (local, fast) ───
        try:
            layer_start = time.monotonic()
            statistical_result = self.statistical.analyze(text, sentences, language=language)
            layer_results['statistical'] = statistical_result
            layer_ms = int((time.monotonic() - layer_start) * 1000)
            logger.info('Layer 1 (Statistical) completed: %.2f (%dms)',
                        statistical_result['ai_probability'], layer_ms)
            if progress_callback:
                progress_callback('statistical', statistical_result['ai_probability'], layer_ms)
        except Exception as exc:
            logger.error('Layer 1 (Statistical) failed: %s', exc)
            layer_results['statistical'] = {
                'ai_probability': 0.0,
                'details': {'error': str(exc), 'status': 'failed'},
            }

        # ─── Layer 3: Supervised Classifier (ML service) ───
        try:
            layer_start = time.monotonic()
            windows = self.aggregator.create_sliding_windows(sentences)

            # Call ML service for classifier predictions
            try:
                ml_result = self.ml_client.predict_classifier(
                    windows=[{'text': w['text'], 'index': i} for i, w in enumerate(windows)],
                    language=language,
                )
                window_scores = ml_result.get('window_scores', [0.5] * len(windows))
            except Exception as ml_exc:
                logger.warning('ML classifier unavailable, using statistical fallback: %s', ml_exc)
                stat_score = layer_results.get('statistical', {}).get('ai_probability', 0.0)
                window_scores = [stat_score] * len(windows)

            # Aggregate window scores to sentence scores
            sentence_scores = self.aggregator.aggregate_sentence_scores(
                sentences, windows, window_scores,
            )

            classifier_ai_prob = self.aggregator.compute_document_score(sentence_scores)
            layer_results['classifier'] = {
                'ai_probability': classifier_ai_prob,
                'details': {
                    'model_version': 'xlm-r-v1.0',
                    'windows_processed': len(windows),
                },
            }

            layer_ms = int((time.monotonic() - layer_start) * 1000)
            logger.info('Layer 3 (Classifier) completed: %.2f (%dms)',
                        classifier_ai_prob, layer_ms)
            if progress_callback:
                progress_callback('classifier', classifier_ai_prob, layer_ms)

        except Exception as exc:
            logger.error('Layer 3 (Classifier) failed: %s', exc)
            # Use statistical score as fallback instead of meaningless 0.5
            stat_fallback = layer_results.get('statistical', {}).get('ai_probability', 0.0)
            sentence_scores = [
                {'text': s, 'index': i, 'score': stat_fallback, 'label': self.postprocessor.score_to_label(stat_fallback)}
                for i, s in enumerate(sentences)
            ]
            layer_results['classifier'] = {
                'ai_probability': stat_fallback,
                'details': {'error': str(exc), 'status': 'failed', 'fallback': 'statistical'},
            }

        # ─── Layers 2, 4, 5: Not active in current release ───
        inactive_layers = {
            'binoculars': {'ai_probability': 0.0, 'details': {'status': 'not_active'}},
            'paraphrase': {'ai_probability': 0.0, 'details': {'status': 'not_active'}, 'detected': False},
            'internet_search': {'ai_probability': 0.0, 'details': {'status': 'not_active'}},
        }
        for layer_name, default_val in inactive_layers.items():
            layer_results.setdefault(layer_name, default_val)

        # ─── Ensemble: Weighted Score ───
        # Only include layers that are active and did not fail
        active_layers = {
            name: result
            for name, result in layer_results.items()
            if (
                result.get('details', {}).get('status') not in ('not_active', 'failed')
                and name in self.weights
            )
        }

        if not active_layers:
            logger.error('No active detection layers available')
            raw_score = 0.0
        else:
            active_weight_sum = sum(self.weights.get(name, 0) for name in active_layers)
            if active_weight_sum > 0:
                raw_score = sum(
                    self.weights.get(name, 0) * result.get('ai_probability', 0)
                    for name, result in active_layers.items()
                ) / active_weight_sum
            else:
                raw_score = 0.0

        # ─── Post-processing ───
        final_result = self.postprocessor.process(layer_results, raw_score)

        # ─── Word Highlights ───
        word_highlights = self.aggregator.compute_word_highlights(
            sentences, sentence_scores, language,
        )

        processing_time_ms = int((time.monotonic() - start_time) * 1000)

        return {
            **final_result,
            'sentence_scores': sentence_scores,
            'word_highlights': word_highlights,
            'layer_details': {
                name: {
                    'score': result.get('ai_probability', 0),
                    **result.get('details', {}),
                }
                for name, result in layer_results.items()
            },
            'processing_time_ms': processing_time_ms,
        }
