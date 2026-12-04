"""
Detex — Plagiarism Celery Tasks.

Async tasks for running plagiarism detection and fact-checking pipelines.
"""

from __future__ import annotations

import logging
import time

from celery import shared_task

logger = logging.getLogger('apps')


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def run_plagiarism_check(self, scan_id: str) -> dict:
    """
    Run the full plagiarism detection pipeline.

    Steps:
    1. Load the PlagiarismScan record and set status to processing.
    2. Split text into shingles (overlapping n-gram windows).
    3. Search for verbatim matches via Elasticsearch match_phrase.
    4. Compute Sentence-BERT embeddings for paraphrase detection.
    5. Calculate cosine similarity against indexed source embeddings.
    6. Create PlagiarismMatch records for all significant matches.
    7. Update scan status and processing time.

    Args:
        scan_id: UUID string of the PlagiarismScan record.

    Returns:
        Dict with scan_id, match_count, and overall_similarity.
    """
    from .models import PlagiarismMatch, PlagiarismScan
    from .services.plagiarism_checker import PlagiarismChecker

    try:
        scan = PlagiarismScan.objects.get(id=scan_id)
    except PlagiarismScan.DoesNotExist:
        logger.error('PlagiarismScan %s not found', scan_id)
        return {'error': 'PlagiarismScan not found'}

    scan.status = 'processing'
    scan.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        checker = PlagiarismChecker()
        results = checker.check(scan.text)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Create match records
        match_objects = [
            PlagiarismMatch(
                plagiarism_scan=scan,
                matched_text=match['matched_text'],
                source_url=match.get('source_url', ''),
                source_title=match.get('source_title', ''),
                similarity_score=match['similarity_score'],
                match_type=match.get('match_type', 'verbatim'),
                position_start=match['position_start'],
                position_end=match['position_end'],
            )
            for match in results.get('matches', [])
        ]
        if match_objects:
            PlagiarismMatch.objects.bulk_create(match_objects)

        # Update scan
        scan.status = 'completed'
        scan.processing_time_ms = elapsed_ms
        scan.save(update_fields=['status', 'processing_time_ms'])

        match_count = len(match_objects)
        overall_similarity = results.get('overall_similarity', 0.0)

        logger.info(
            'Plagiarism scan %s completed: %d matches, %.1f%% similarity (%dms)',
            scan_id, match_count, overall_similarity, elapsed_ms,
        )

        return {
            'scan_id': scan_id,
            'match_count': match_count,
            'overall_similarity': overall_similarity,
        }

    except Exception as exc:
        logger.error(
            'Plagiarism check failed for scan %s: %s', scan_id, exc, exc_info=True,
        )
        scan.status = 'failed'
        scan.error_message = str(exc)
        scan.save(update_fields=['status', 'error_message'])
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def run_fact_check(self, scan_id: str) -> dict:
    """
    Run the full fact-checking pipeline.

    Steps:
    1. Load the FactCheckScan record and set status to processing.
    2. Extract verifiable factual claims from the text using NLP.
    3. Search the web for supporting/contradicting evidence.
    4. Cross-reference claims against multiple sources.
    5. Score each claim's accuracy and assign verification status.
    6. Create FactCheckResult and FactClaim records.
    7. Compute overall accuracy score.

    Args:
        scan_id: UUID string of the FactCheckScan record.

    Returns:
        Dict with scan_id, total_claims, and overall_accuracy.
    """
    from .models import FactCheckResult, FactCheckScan, FactClaim
    from .services.fact_checker import FactChecker

    try:
        scan = FactCheckScan.objects.get(id=scan_id)
    except FactCheckScan.DoesNotExist:
        logger.error('FactCheckScan %s not found', scan_id)
        return {'error': 'FactCheckScan not found'}

    scan.status = 'processing'
    scan.save(update_fields=['status'])

    start_time = time.monotonic()

    try:
        checker = FactChecker()
        results = checker.check(scan.text)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        # Create result record
        overall_accuracy = results.get('overall_accuracy', 0.0)
        fact_result = FactCheckResult.objects.create(
            fact_check_scan=scan,
            overall_accuracy=overall_accuracy,
        )

        # Create claim records
        claim_objects = [
            FactClaim(
                fact_check=fact_result,
                claim_text=claim['claim_text'],
                verification_status=claim.get('verification_status', 'unverified'),
                confidence=claim.get('confidence', 0.0),
                sources=claim.get('sources', []),
                explanation=claim.get('explanation', ''),
            )
            for claim in results.get('claims', [])
        ]
        if claim_objects:
            FactClaim.objects.bulk_create(claim_objects)

        # Update scan
        scan.status = 'completed'
        scan.processing_time_ms = elapsed_ms
        scan.save(update_fields=['status', 'processing_time_ms'])

        total_claims = len(claim_objects)

        logger.info(
            'Fact-check scan %s completed: %d claims, %.1f%% accuracy (%dms)',
            scan_id, total_claims, overall_accuracy, elapsed_ms,
        )

        return {
            'scan_id': scan_id,
            'total_claims': total_claims,
            'overall_accuracy': overall_accuracy,
        }

    except Exception as exc:
        logger.error(
            'Fact-check failed for scan %s: %s', scan_id, exc, exc_info=True,
        )
        scan.status = 'failed'
        scan.save(update_fields=['status'])
        raise self.retry(exc=exc)
