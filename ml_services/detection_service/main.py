"""
Detex ML Detection Service — FastAPI Application.

Provides ML inference endpoints for the 5-layer detection pipeline.
Models are loaded at startup and kept in memory for fast inference.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager

import torch
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import config
from .models.classifier import XLMRobertaClassifier
from .models.statistical import BurstinessCalculator, PerplexityCalculator
from .schemas import (
    DetectionRequest,
    DetectionResponse,
    HealthResponse,
    LayerResult,
    SentenceRequest,
    WindowRequest,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Security: API key authentication
# ---------------------------------------------------------------------------
_ML_INTERNAL_API_KEY = os.getenv('ML_INTERNAL_API_KEY', '')

MAX_INPUT_TEXT_LENGTH = 100_000  # characters


async def verify_api_key(request: Request) -> None:
    """Validate the X-API-Key header against the configured internal key."""
    if not _ML_INTERNAL_API_KEY:
        # No key configured — reject all requests (fail-closed)
        raise HTTPException(status_code=500, detail='ML_INTERNAL_API_KEY not configured')
    api_key = request.headers.get('X-API-Key', '')
    if api_key != _ML_INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail='Invalid or missing API key')


# ---------------------------------------------------------------------------
# Middleware: request timeout (30 s)
# ---------------------------------------------------------------------------
REQUEST_TIMEOUT_SECONDS = 30


class TimeoutMiddleware(BaseHTTPMiddleware):
    """Abort requests that exceed the configured timeout."""

    async def dispatch(self, request: Request, call_next):
        try:
            return await asyncio.wait_for(
                call_next(request),
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            return JSONResponse(
                status_code=504,
                content={'detail': f'Request timed out after {REQUEST_TIMEOUT_SECONDS}s'},
            )

# Global model registry
models: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load ML models at startup, clean up at shutdown."""
    logger.info('Loading ML models on device: %s', config.DEVICE)

    # Layer 1: Statistical
    perplexity = PerplexityCalculator(model_name=config.STATISTICAL_MODEL, device=config.DEVICE)
    perplexity.load()
    models['perplexity'] = perplexity
    models['burstiness'] = BurstinessCalculator()

    # Layer 3: Classifier
    classifier = XLMRobertaClassifier(model_name=config.CLASSIFIER_MODEL, device=config.DEVICE)
    classifier.load()
    models['classifier'] = classifier

    gpu_mem = torch.cuda.memory_allocated() / 1e9 if torch.cuda.is_available() else 0
    logger.info('All models loaded. GPU memory: %.1f GB. Models: %d', gpu_mem, len(models))

    yield

    # Cleanup
    models.clear()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    logger.info('ML models unloaded.')


app = FastAPI(
    title='Detex ML Detection Service',
    description='AI text detection inference service with multi-layer ensemble.',
    version='1.0.0',
    lifespan=lifespan,
    dependencies=[Depends(verify_api_key)],
)

# CORS
_allowed_origins = [
    o.strip()
    for o in os.getenv('CORS_ALLOWED_ORIGINS', '').split(',')
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins or ['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# Timeout middleware
app.add_middleware(TimeoutMiddleware)


@app.post('/predict', response_model=DetectionResponse)
async def predict(request: DetectionRequest) -> DetectionResponse:
    """
    Run detection prediction across all requested layers.

    Returns per-layer AI probability scores and per-window scores
    for sentence-level aggregation.
    """
    # Input size validation
    if len(request.text) > MAX_INPUT_TEXT_LENGTH:
        raise HTTPException(
            status_code=413,
            detail=f'Text exceeds maximum length of {MAX_INPUT_TEXT_LENGTH} characters',
        )

    start_time = time.time()
    results = {}

    # Split into sentences for processing
    sentences = _split_sentences(request.text)

    # Layer 1: Statistical
    if 'statistical' in request.layers:
        try:
            ppl = models['perplexity'].compute_perplexity(request.text)
            sent_ppls = [models['perplexity'].compute_perplexity(s) for s in sentences]
            sent_lengths = [len(s.split()) for s in sentences]
            burst = models['burstiness'].compute(sent_ppls, sent_lengths)

            # Compute AI probability from statistical features
            ppl_normalized = min(1.0, max(0.0, 1.0 - (ppl - 10) / 100))
            burst_normalized = 1.0 - burst['score']
            ai_prob = 0.6 * ppl_normalized + 0.4 * burst_normalized

            results['statistical'] = LayerResult(
                ai_probability=round(ai_prob, 4),
                details={
                    'perplexity': round(ppl, 2),
                    'burstiness': burst,
                },
            )
        except Exception as exc:
            logger.error('Statistical layer failed: %s', exc)
            results['statistical'] = LayerResult(ai_probability=0.5, details={'error': str(exc)})

    # Layer 3: Classifier
    window_scores = []
    if 'classifier' in request.layers:
        try:
            windows = _create_windows(sentences)
            window_dicts = [{'text': w} for w in windows]
            window_scores = models['classifier'].predict_windows(window_dicts, request.language)

            avg_score = sum(window_scores) / max(1, len(window_scores))
            results['classifier'] = LayerResult(
                ai_probability=round(avg_score, 4),
                details={'windows_processed': len(windows)},
            )
        except Exception as exc:
            logger.error('Classifier layer failed: %s', exc)
            results['classifier'] = LayerResult(ai_probability=0.5, details={'error': str(exc)})

    elapsed_ms = int((time.time() - start_time) * 1000)

    return DetectionResponse(
        statistical=results.get('statistical'),
        classifier=results.get('classifier'),
        window_scores=window_scores,
        processing_time_ms=elapsed_ms,
    )


@app.post('/predict/statistical')
async def predict_statistical(request: SentenceRequest) -> LayerResult:
    """Run Layer 1 statistical analysis only."""
    ppl = models['perplexity'].compute_perplexity(request.text)
    sent_ppls = [models['perplexity'].compute_perplexity(s) for s in request.sentences]
    sent_lengths = [len(s.split()) for s in request.sentences]
    burst = models['burstiness'].compute(sent_ppls, sent_lengths)

    ppl_normalized = min(1.0, max(0.0, 1.0 - (ppl - 10) / 100))
    ai_prob = 0.6 * ppl_normalized + 0.4 * (1.0 - burst['score'])

    return LayerResult(
        ai_probability=round(ai_prob, 4),
        details={'perplexity': round(ppl, 2), 'burstiness': burst},
    )


@app.post('/predict/classifier')
async def predict_classifier(request: WindowRequest) -> dict:
    """Run Layer 3 classifier on sliding windows."""
    window_dicts = [w.model_dump() for w in request.windows]
    scores = models['classifier'].predict_windows(window_dicts, request.language)
    avg_score = sum(scores) / max(1, len(scores))
    return {
        'ai_probability': round(avg_score, 4),
        'window_scores': scores,
        'details': {'windows_processed': len(request.windows)},
    }


@app.get('/health', response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status='healthy',
        gpu_available=torch.cuda.is_available(),
        models_loaded=len(models),
        device=config.DEVICE,
    )


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    import re
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def _create_windows(sentences: list[str], window_size: int = 7, stride: int = 1) -> list[str]:
    """Create sliding windows from sentences."""
    if len(sentences) <= window_size:
        return [' '.join(sentences)]

    windows = []
    for i in range(0, max(1, len(sentences) - window_size + 1), stride):
        window = sentences[i:i + window_size]
        windows.append(' '.join(window))
    return windows
