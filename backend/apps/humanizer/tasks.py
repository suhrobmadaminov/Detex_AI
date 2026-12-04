"""
Detex — Humanizer Celery Tasks.

Main humanization pipeline with self-detection loop (up to 3 iterations).
"""

from __future__ import annotations

import logging
import time

from celery import shared_task
from django.conf import settings

logger = logging.getLogger('apps')


@shared_task(bind=True, max_retries=3, default_retry_delay=15)
def run_humanize_pipeline(self, request_id: str) -> dict:
    """
    Run the humanization pipeline with self-detection loop.

    Pipeline:
    1. Detect AI score of original text
    2. Humanize text via ML service
    3. Check quality (meaning preservation, grammar)
    4. Self-detect: run own detection on humanized text
    5. If AI score > 20%, repeat humanization (up to 3 iterations)
    6. Save final result
    """
    from .models import HumanizeRequest, HumanizeResult
    from .services.humanize_engine import HumanizerClient
    from .services.quality_check import QualityChecker
    from .services.self_detection import SelfDetector

    try:
        req = HumanizeRequest.objects.get(id=request_id)
    except HumanizeRequest.DoesNotExist:
        logger.error('HumanizeRequest %s not found', request_id)
        return {'error': 'Request not found'}

    req.status = 'processing'
    req.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        humanizer = HumanizerClient()
        quality_checker = QualityChecker()
        self_detector = SelfDetector()

        # Step 1: Get AI score of original
        ai_score_before = self_detector.detect(req.original_text)

        # Step 2-5: Humanize with self-detection loop
        current_text = req.original_text
        max_iterations = settings.DETEX_HUMANIZER_MAX_ITERATIONS
        target_score = settings.DETEX_HUMANIZER_TARGET_SCORE * 100
        iteration_details = []

        style_embedding = None
        if req.use_style_fingerprint:
            try:
                fingerprint = req.user.style_fingerprint
                if fingerprint and fingerprint.is_active:
                    style_embedding = fingerprint.style_embedding
            except Exception:
                pass

        for iteration in range(1, max_iterations + 1):
            logger.info(
                'Humanize iteration %d/%d for request %s',
                iteration, max_iterations, request_id,
            )

            # Humanize
            humanized = humanizer.humanize(
                text=current_text,
                language=req.language,
                readability=req.readability,
                purpose=req.purpose,
                intensity=req.intensity,
                style_embedding=style_embedding,
            )

            humanized_text = humanized.get('humanized_text', current_text)
            meaning_score = humanized.get('meaning_preservation', 0.0)

            # Self-detect
            ai_score_after = self_detector.detect(humanized_text)

            # Quality check
            quality = quality_checker.check(
                original=req.original_text,
                humanized=humanized_text,
            )

            iteration_details.append({
                'iteration': iteration,
                'ai_score': ai_score_after,
                'meaning_preservation': meaning_score,
                'grammar_score': quality.get('grammar_score', 0.0),
                'text_preview': humanized_text[:200],
            })

            logger.info(
                'Iteration %d: AI score %.1f%%, meaning %.2f',
                iteration, ai_score_after, meaning_score,
            )

            # If passes threshold, we're done
            if ai_score_after <= target_score:
                current_text = humanized_text
                break

            # Otherwise, use this as input for next iteration with deeper intensity
            current_text = humanized_text

        # Step 6: Save result
        processing_time_ms = int((time.monotonic() - start_time) * 1000)

        result = HumanizeResult.objects.create(
            request=req,
            humanized_text=current_text,
            meaning_preservation=iteration_details[-1]['meaning_preservation'] if iteration_details else 0.0,
            ai_score_before=ai_score_before,
            ai_score_after=iteration_details[-1]['ai_score'] if iteration_details else 0.0,
            grammar_score=iteration_details[-1].get('grammar_score', 0.0) if iteration_details else 0.0,
            fluency_score=0.9,
            iterations_count=len(iteration_details),
            iteration_details=iteration_details,
            original_word_count=len(req.original_text.split()),
            humanized_word_count=len(current_text.split()),
        )

        req.status = 'completed'
        req.processing_time_ms = processing_time_ms
        req.save(update_fields=['status', 'processing_time_ms'])

        logger.info(
            'Humanize %s completed: %.1f%% → %.1f%% AI (%d iterations, %dms)',
            request_id, ai_score_before, result.ai_score_after,
            result.iterations_count, processing_time_ms,
        )

        return {
            'request_id': request_id,
            'ai_score_before': ai_score_before,
            'ai_score_after': result.ai_score_after,
            'iterations': result.iterations_count,
        }

    except Exception as exc:
        logger.error('Humanize pipeline failed for %s: %s', request_id, exc, exc_info=True)
        req.status = 'failed'
        req.error_message = str(exc)
        req.save(update_fields=['status', 'error_message'])
        raise self.retry(exc=exc)
