"""
Detex — Detection Celery Tasks.

Async tasks for running the AI detection pipeline, batch processing,
and cleanup of old scans.
"""

from __future__ import annotations

import logging

from asgiref.sync import async_to_sync
from celery import shared_task
from channels.layers import get_channel_layer
from django.utils import timezone

logger = logging.getLogger('apps')


def _send_progress(scan_id: str, layer: str, score: float, time_ms: int, progress: int) -> None:
    """Send progress update via WebSocket channel."""
    try:
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                f'scan_{scan_id}',
                {
                    'type': 'scan_progress',
                    'data': {
                        'type': 'layer_complete',
                        'layer': layer,
                        'score': score,
                        'time_ms': time_ms,
                        'progress': progress,
                    },
                },
            )
    except Exception as exc:
        logger.debug('WebSocket progress send failed: %s', exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def run_detection_pipeline(self, scan_id: str, language: str = 'auto') -> dict:
    """
    Run the full AI detection pipeline for a scan.

    This is the main Celery task that:
    1. Loads the scan from DB
    2. Preprocesses the text
    3. Runs the ensemble detection
    4. Saves results to DB
    5. Sends WebSocket progress updates

    Args:
        scan_id: UUID string of the Scan record.
        language: Language code or 'auto'.

    Returns:
        Dict with scan_id and classification result.
    """
    from .models import Scan, ScanResult
    from .services.ensemble import DetectionEnsemble
    from .services.preprocessor import TextPreprocessor

    try:
        scan = Scan.objects.get(id=scan_id)
    except Scan.DoesNotExist:
        logger.error('Scan %s not found', scan_id)
        return {'error': 'Scan not found'}

    # Update status to processing
    scan.status = 'processing'
    scan.save(update_fields=['status'])

    try:
        # ─── Preprocessing ───
        preprocessor = TextPreprocessor()
        preprocessed = preprocessor.preprocess(scan.text, language)

        # Update scan metadata
        scan.word_count = preprocessed['word_count']
        scan.character_count = preprocessed['character_count']
        scan.sentence_count = preprocessed['sentence_count']
        scan.language_detected = preprocessed['language']
        scan.save(update_fields=[
            'word_count', 'character_count', 'sentence_count', 'language_detected',
        ])

        # ─── Progress callback ───
        progress_step = 0

        def progress_callback(layer: str, score: float, time_ms: int) -> None:
            nonlocal progress_step
            progress_step += 1
            progress_pct = min(90, progress_step * 20)
            _send_progress(scan_id, layer, score, time_ms, progress_pct)

        # ─── Run Ensemble ───
        ensemble = DetectionEnsemble()
        result = ensemble.run(
            text=preprocessed['text'],
            sentences=preprocessed['sentences'],
            language=preprocessed['language'],
            progress_callback=progress_callback,
        )

        # ─── Save Results ───
        scan_result = ScanResult.objects.create(
            scan=scan,
            ai_percentage=result['ai_percentage'],
            human_percentage=result['human_percentage'],
            classification=result['classification'],
            confidence=result['confidence'],
            raw_score=result['raw_score'],
            calibrated_score=result['calibrated_score'],
            sentence_scores=result['sentence_scores'],
            word_highlights=result['word_highlights'],
            layer_details=result['layer_details'],
        )

        # Update scan as completed
        scan.status = 'completed'
        scan.processing_time_ms = result['processing_time_ms']
        scan.save(update_fields=['status', 'processing_time_ms'])

        # Send completion via WebSocket
        _send_progress(scan_id, 'complete', result['ai_percentage'] / 100, result['processing_time_ms'], 100)

        logger.info(
            'Scan %s completed: %.1f%% AI (%s, %s confidence, %dms)',
            scan_id,
            result['ai_percentage'],
            result['classification'],
            result['confidence'],
            result['processing_time_ms'],
        )

        return {
            'scan_id': scan_id,
            'ai_percentage': result['ai_percentage'],
            'classification': result['classification'],
            'confidence': result['confidence'],
        }

    except Exception as exc:
        logger.error('Detection pipeline failed for scan %s: %s', scan_id, exc, exc_info=True)
        scan.status = 'failed'
        scan.error_message = str(exc)
        scan.save(update_fields=['status', 'error_message'])
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=1)
def cleanup_old_scans(self) -> None:
    """
    Cleanup old scans based on user plan data retention policies.

    Scheduled to run daily via Celery Beat.
    Free plan: delete after 7 days
    Pro plan: delete after 90 days
    Team/Education: delete after 365 days
    """
    from .models import Scan

    now = timezone.now()

    # Free plan: 7 days retention
    free_cutoff = now - timezone.timedelta(days=7)
    deleted_free = Scan.objects.filter(
        user__subscription__plan__name='free',
        created_at__lt=free_cutoff,
    ).delete()

    # Pro plan: 90 days retention
    pro_cutoff = now - timezone.timedelta(days=90)
    deleted_pro = Scan.objects.filter(
        user__subscription__plan__name='pro',
        created_at__lt=pro_cutoff,
    ).delete()

    logger.info(
        'Scan cleanup: free=%s, pro=%s',
        deleted_free[0], deleted_pro[0],
    )


@shared_task(bind=True, max_retries=2)
def reprocess_failed_scans(self) -> None:
    """Retry processing failed scans (up to 3 total attempts)."""
    from .models import Scan

    failed_scans = Scan.objects.filter(
        status='failed',
        created_at__gte=timezone.now() - timezone.timedelta(hours=24),
    )[:10]

    for scan in failed_scans:
        run_detection_pipeline.delay(str(scan.id), scan.language_detected or 'auto')
        logger.info('Reprocessing failed scan: %s', scan.id)
