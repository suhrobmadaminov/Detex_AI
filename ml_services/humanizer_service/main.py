"""FastAPI application for the Detex Humanizer ML service."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from config import MLConfig
from models.humanizer import HumanizerModel
from schemas import HealthResponse, HumanizeRequest, HumanizeResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Security: API key authentication
# ---------------------------------------------------------------------------
_ML_INTERNAL_API_KEY = os.getenv('ML_INTERNAL_API_KEY', '')


async def verify_api_key(request: Request) -> None:
    """Validate the X-API-Key header against the configured internal key."""
    if not _ML_INTERNAL_API_KEY:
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

# ---------------------------------------------------------------------------
# Global model reference (populated during lifespan startup)
# ---------------------------------------------------------------------------
_model: HumanizerModel | None = None


def get_model() -> HumanizerModel:
    if _model is None:
        raise HTTPException(status_code=503, detail="Model is not loaded yet")
    return _model


# ---------------------------------------------------------------------------
# Lifespan: load model on startup, release on shutdown
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    global _model  # noqa: PLW0603
    logger.info("Starting model load ...")
    _model = HumanizerModel()
    _model.load()
    if _model.is_fallback:
        logger.warning("Running in FALLBACK (synonym-replacement) mode")
    else:
        logger.info("Model ready on device=%s", MLConfig.resolve_device())
    yield
    logger.info("Shutting down humanizer service")
    _model = None


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Detex Humanizer Service",
    version="1.0.0",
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


@app.post("/humanize", response_model=HumanizeResponse)
async def humanize(request: HumanizeRequest) -> HumanizeResponse:
    """Rewrite *request.text* so it reads as human-authored."""
    model = get_model()
    start = time.perf_counter()

    try:
        prompt = model.build_prompt(
            text=request.text,
            language=request.language,
            readability=request.readability,
            purpose=request.purpose,
            intensity=request.intensity,
        )

        humanized_text = model.generate(
            prompt=prompt,
            temperature=MLConfig.TEMPERATURE,
            max_tokens=MLConfig.MAX_TOKENS,
        )

        if not humanized_text:
            raise ValueError("Model returned empty output")

        meaning_preservation = model.compute_similarity(request.text, humanized_text)
        elapsed_ms = (time.perf_counter() - start) * 1000

        return HumanizeResponse(
            humanized_text=humanized_text,
            meaning_preservation=round(meaning_preservation, 4),
            processing_time_ms=round(elapsed_ms, 2),
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Humanization failed")
        raise HTTPException(status_code=500, detail=f"Humanization error: {exc}") from exc


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return service health status."""
    model = _model
    return HealthResponse(
        status="ok" if model is not None and model.is_loaded else "degraded",
        model_loaded=model.is_loaded if model is not None else False,
        device=MLConfig.resolve_device(),
    )


# ---------------------------------------------------------------------------
# Standalone entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=MLConfig.HOST,
        port=MLConfig.PORT,
        reload=False,
    )
