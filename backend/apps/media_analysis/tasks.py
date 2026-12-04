"""
Detex — Media Analysis Celery Tasks.

Async tasks for running video, audio, and image deepfake
detection pipelines with per-frame/segment analysis.
"""

from __future__ import annotations

import logging
import time

from celery import shared_task

logger = logging.getLogger('apps')


def _mark_failed(scan, error_msg: str) -> None:
    """Mark a MediaScan as failed with the given error message."""
    scan.status = 'failed'
    scan.error_message = str(error_msg)
    scan.save(update_fields=['status', 'error_message'])


def _determine_classification(ai_probability: float) -> tuple[str, bool, str]:
    """
    Determine classification, is_synthetic flag, and confidence level
    from an overall AI probability score.

    Args:
        ai_probability: Score from 0 to 100.

    Returns:
        Tuple of (classification, is_synthetic, confidence).
    """
    if ai_probability >= 75.0:
        return 'synthetic', True, 'high'
    elif ai_probability >= 50.0:
        return 'synthetic', True, 'medium'
    elif ai_probability >= 30.0:
        return 'uncertain', False, 'low'
    elif ai_probability >= 15.0:
        return 'real', False, 'medium'
    else:
        return 'real', False, 'high'


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def analyze_video_task(self, scan_id: str) -> dict:
    """
    Run the full video deepfake detection pipeline.

    Steps:
    1. Load the MediaScan record and set status to processing.
    2. Extract key frames from the video using FFmpeg.
    3. Run per-frame classification (ViT-based face forgery detector).
    4. Perform temporal consistency analysis across frames.
    5. Aggregate per-frame scores into an overall probability.
    6. Save VideoFrameAnalysis records and MediaScanResult.

    Args:
        scan_id: UUID string of the MediaScan record.

    Returns:
        Dict with scan_id, classification, and ai_probability.
    """
    from .models import MediaScan, MediaScanResult, VideoFrameAnalysis
    from .services.video_analyzer import VideoAnalyzer

    try:
        scan = MediaScan.objects.get(id=scan_id)
    except MediaScan.DoesNotExist:
        logger.error('MediaScan %s not found', scan_id)
        return {'error': 'MediaScan not found'}

    scan.status = 'processing'
    scan.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        analyzer = VideoAnalyzer()
        result = analyzer.analyze(scan.file.path)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Save per-frame analyses
        frame_objects = [
            VideoFrameAnalysis(
                media_scan=scan,
                frame_number=frame['frame_number'],
                timestamp_seconds=frame['timestamp_seconds'],
                ai_probability=frame['ai_probability'],
                face_detected=frame.get('face_detected', False),
                details=frame.get('details', {}),
            )
            for frame in result.get('frames', [])
        ]
        if frame_objects:
            VideoFrameAnalysis.objects.bulk_create(frame_objects)

        # Determine classification
        ai_prob = result['ai_probability']
        classification, is_synthetic, confidence = _determine_classification(ai_prob)

        # Save overall result
        MediaScanResult.objects.create(
            media_scan=scan,
            ai_probability=ai_prob,
            is_synthetic=is_synthetic,
            classification=classification,
            confidence=confidence,
            details=result.get('details', {}),
            heatmap_url=result.get('heatmap_url'),
        )

        # Update scan metadata
        scan.status = 'completed'
        scan.processing_time_ms = elapsed_ms
        scan.duration_seconds = result.get('duration_seconds')
        scan.save(update_fields=['status', 'processing_time_ms', 'duration_seconds'])

        logger.info(
            'Video scan %s completed: %.1f%% AI (%s, %s confidence, %dms)',
            scan_id, ai_prob, classification, confidence, elapsed_ms,
        )

        return {
            'scan_id': scan_id,
            'ai_probability': ai_prob,
            'classification': classification,
        }

    except Exception as exc:
        logger.error(
            'Video analysis failed for scan %s: %s', scan_id, exc, exc_info=True,
        )
        _mark_failed(scan, str(exc))
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def analyze_audio_task(self, scan_id: str) -> dict:
    """
    Run the full audio deepfake detection pipeline.

    Steps:
    1. Load the MediaScan record and set status to processing.
    2. Convert audio to WAV format if needed.
    3. Generate mel spectrogram and run CNN classifier.
    4. Run wav2vec2-based synthetic speech detector.
    5. Optionally transcribe audio with Whisper and score text.
    6. Segment-level analysis for temporal breakdown.
    7. Aggregate scores and save AudioSegmentAnalysis + MediaScanResult.

    Args:
        scan_id: UUID string of the MediaScan record.

    Returns:
        Dict with scan_id, classification, and ai_probability.
    """
    from .models import AudioSegmentAnalysis, MediaScan, MediaScanResult
    from .services.audio_analyzer import AudioAnalyzer

    try:
        scan = MediaScan.objects.get(id=scan_id)
    except MediaScan.DoesNotExist:
        logger.error('MediaScan %s not found', scan_id)
        return {'error': 'MediaScan not found'}

    scan.status = 'processing'
    scan.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        analyzer = AudioAnalyzer()
        result = analyzer.analyze(scan.file.path)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Save per-segment analyses
        segment_objects = [
            AudioSegmentAnalysis(
                media_scan=scan,
                start_seconds=segment['start_seconds'],
                end_seconds=segment['end_seconds'],
                ai_probability=segment['ai_probability'],
                details=segment.get('details', {}),
            )
            for segment in result.get('segments', [])
        ]
        if segment_objects:
            AudioSegmentAnalysis.objects.bulk_create(segment_objects)

        # Determine classification
        ai_prob = result['ai_probability']
        classification, is_synthetic, confidence = _determine_classification(ai_prob)

        # Save overall result
        MediaScanResult.objects.create(
            media_scan=scan,
            ai_probability=ai_prob,
            is_synthetic=is_synthetic,
            classification=classification,
            confidence=confidence,
            details=result.get('details', {}),
            transcription=result.get('transcription'),
            text_ai_score=result.get('text_ai_score'),
        )

        # Update scan metadata
        scan.status = 'completed'
        scan.processing_time_ms = elapsed_ms
        scan.duration_seconds = result.get('duration_seconds')
        scan.save(update_fields=['status', 'processing_time_ms', 'duration_seconds'])

        logger.info(
            'Audio scan %s completed: %.1f%% AI (%s, %s confidence, %dms)',
            scan_id, ai_prob, classification, confidence, elapsed_ms,
        )

        return {
            'scan_id': scan_id,
            'ai_probability': ai_prob,
            'classification': classification,
        }

    except Exception as exc:
        logger.error(
            'Audio analysis failed for scan %s: %s', scan_id, exc, exc_info=True,
        )
        _mark_failed(scan, str(exc))
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def analyze_image_task(self, scan_id: str) -> dict:
    """
    Run the full image deepfake detection pipeline.

    Steps:
    1. Load the MediaScan record and set status to processing.
    2. Run ViT-based AI-generated image classifier.
    3. Perform frequency domain analysis (DCT/FFT anomalies).
    4. Check EXIF/metadata for AI generator signatures.
    5. Generate manipulation heatmap via GradCAM.
    6. Aggregate scores and save MediaScanResult.

    Args:
        scan_id: UUID string of the MediaScan record.

    Returns:
        Dict with scan_id, classification, and ai_probability.
    """
    from .models import MediaScan, MediaScanResult
    from .services.image_analyzer import ImageAnalyzer

    try:
        scan = MediaScan.objects.get(id=scan_id)
    except MediaScan.DoesNotExist:
        logger.error('MediaScan %s not found', scan_id)
        return {'error': 'MediaScan not found'}

    scan.status = 'processing'
    scan.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        analyzer = ImageAnalyzer()
        result = analyzer.analyze(scan.file.path)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Determine classification
        ai_prob = result['ai_probability']
        classification, is_synthetic, confidence = _determine_classification(ai_prob)

        # Save overall result
        MediaScanResult.objects.create(
            media_scan=scan,
            ai_probability=ai_prob,
            is_synthetic=is_synthetic,
            classification=classification,
            confidence=confidence,
            details=result.get('details', {}),
            heatmap_url=result.get('heatmap_url'),
        )

        # Update scan metadata
        scan.status = 'completed'
        scan.processing_time_ms = elapsed_ms
        scan.save(update_fields=['status', 'processing_time_ms'])

        logger.info(
            'Image scan %s completed: %.1f%% AI (%s, %s confidence, %dms)',
            scan_id, ai_prob, classification, confidence, elapsed_ms,
        )

        return {
            'scan_id': scan_id,
            'ai_probability': ai_prob,
            'classification': classification,
        }

    except Exception as exc:
        logger.error(
            'Image analysis failed for scan %s: %s', scan_id, exc, exc_info=True,
        )
        _mark_failed(scan, str(exc))
        raise self.retry(exc=exc)
