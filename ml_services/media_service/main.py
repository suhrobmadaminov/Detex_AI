"""FastAPI application for the Detex Media Analysis ML service."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from config import Config
from models.ai_image import AIImageDetector
from models.deepfake import DeepfakeDetector
from models.voice_clone import VoiceCloneDetector
from schemas import (
    AudioAnalyzeResponse,
    HealthResponse,
    ImageAnalyzeResponse,
    VideoAnalyzeResponse,
)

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
# File type validation via magic bytes
# ---------------------------------------------------------------------------
# Mapping of magic byte signatures to media types
_MAGIC_SIGNATURES = {
    # Video
    b'\x00\x00\x00\x1cftyp': 'video',   # MP4/MOV (ftyp box)
    b'\x00\x00\x00\x18ftyp': 'video',   # MP4 variant
    b'\x00\x00\x00\x20ftyp': 'video',   # MP4 variant
    b'\x1a\x45\xdf\xa3': 'video',       # WebM/MKV (EBML)
    b'\x52\x49\x46\x46': 'video',       # AVI (RIFF) — also WAV, handled below
    b'\x46\x4c\x56': 'video',           # FLV
    # Audio
    b'\xff\xfb': 'audio',               # MP3 (ID3v1 / sync)
    b'\xff\xf3': 'audio',               # MP3 variant
    b'\xff\xf2': 'audio',               # MP3 variant
    b'\x49\x44\x33': 'audio',           # MP3 with ID3v2 header
    b'\x4f\x67\x67\x53': 'audio',       # OGG
    b'\x66\x4c\x61\x43': 'audio',       # FLAC
    # Image
    b'\xff\xd8\xff': 'image',           # JPEG
    b'\x89\x50\x4e\x47': 'image',       # PNG
    b'\x52\x49\x46\x46': 'image',       # WebP (RIFF) — disambiguate below
    b'\x47\x49\x46\x38': 'image',       # GIF
    b'\x42\x4d': 'image',               # BMP
}


def detect_file_type_by_magic(content: bytes) -> str | None:
    """
    Detect media type from the first bytes of file content (magic bytes).

    Returns 'video', 'audio', 'image', or None.
    """
    if len(content) < 12:
        return None

    # RIFF container: could be AVI, WAV, or WebP
    if content[:4] == b'\x52\x49\x46\x46':
        riff_type = content[8:12]
        if riff_type == b'AVI ':
            return 'video'
        elif riff_type == b'WAVE':
            return 'audio'
        elif riff_type == b'WEBP':
            return 'image'
        return None

    # ftyp box (MP4/MOV): check bytes 4-8
    if content[4:8] == b'ftyp':
        return 'video'

    # Check other signatures
    for sig, media_type in _MAGIC_SIGNATURES.items():
        if sig == b'\x52\x49\x46\x46':
            continue  # Already handled above
        if content[:len(sig)] == sig:
            return media_type

    return None

# ---------------------------------------------------------------------------
# Global model references
# ---------------------------------------------------------------------------
_deepfake: DeepfakeDetector | None = None
_voice_clone: VoiceCloneDetector | None = None
_ai_image: AIImageDetector | None = None


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    global _deepfake, _voice_clone, _ai_image  # noqa: PLW0603

    logger.info("Loading media analysis models ...")

    _deepfake = DeepfakeDetector()
    _deepfake.load()

    _voice_clone = VoiceCloneDetector()
    _voice_clone.load()

    _ai_image = AIImageDetector()
    _ai_image.load()

    logger.info(
        "Models ready  deepfake=%s  voice_clone=%s  ai_image=%s  device=%s",
        _deepfake.is_loaded,
        _voice_clone.is_loaded,
        _ai_image.is_loaded,
        Config.resolve_device(),
    )
    yield
    logger.info("Shutting down media analysis service")
    _deepfake = _voice_clone = _ai_image = None


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Detex Media Analysis Service",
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


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/analyze/video", response_model=VideoAnalyzeResponse)
async def analyze_video(file: UploadFile) -> VideoAnalyzeResponse:
    """Analyse an uploaded video for deepfake manipulation."""
    if _deepfake is None:
        raise HTTPException(status_code=503, detail="Deepfake detector not loaded")

    content = await file.read()
    if len(content) > Config.MAX_VIDEO_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Video exceeds maximum size of {Config.MAX_VIDEO_SIZE // (1024 * 1024)} MB",
        )

    # Validate file type via magic bytes
    detected_type = detect_file_type_by_magic(content)
    if detected_type != 'video':
        raise HTTPException(
            status_code=415,
            detail=f"Invalid file type: expected video, detected {detected_type or 'unknown'}",
        )

    start = time.perf_counter()
    result = _deepfake.predict(content)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return VideoAnalyzeResponse(
        is_deepfake=result["is_deepfake"],
        confidence=result["confidence"],
        frames_analyzed=result["frames_analyzed"],
        face_detected=result["face_detected"],
        details=result.get("details", {}),
        processing_time_ms=round(elapsed_ms, 2),
    )


@app.post("/analyze/audio", response_model=AudioAnalyzeResponse)
async def analyze_audio(file: UploadFile) -> AudioAnalyzeResponse:
    """Analyse an uploaded audio file for voice cloning."""
    if _voice_clone is None:
        raise HTTPException(status_code=503, detail="Voice clone detector not loaded")

    content = await file.read()
    if len(content) > Config.MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Audio exceeds maximum size of {Config.MAX_AUDIO_SIZE // (1024 * 1024)} MB",
        )

    # Validate file type via magic bytes
    detected_type = detect_file_type_by_magic(content)
    if detected_type != 'audio':
        raise HTTPException(
            status_code=415,
            detail=f"Invalid file type: expected audio, detected {detected_type or 'unknown'}",
        )

    start = time.perf_counter()
    result = _voice_clone.predict(content)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return AudioAnalyzeResponse(
        is_cloned=result["is_cloned"],
        confidence=result["confidence"],
        duration_seconds=result["duration_seconds"],
        details=result.get("details", {}),
        processing_time_ms=round(elapsed_ms, 2),
    )


@app.post("/analyze/image", response_model=ImageAnalyzeResponse)
async def analyze_image(file: UploadFile) -> ImageAnalyzeResponse:
    """Analyse an uploaded image for AI generation."""
    if _ai_image is None:
        raise HTTPException(status_code=503, detail="AI image detector not loaded")

    content = await file.read()
    if len(content) > Config.MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Image exceeds maximum size of {Config.MAX_IMAGE_SIZE // (1024 * 1024)} MB",
        )

    # Validate file type via magic bytes
    detected_type = detect_file_type_by_magic(content)
    if detected_type != 'image':
        raise HTTPException(
            status_code=415,
            detail=f"Invalid file type: expected image, detected {detected_type or 'unknown'}",
        )

    start = time.perf_counter()
    result = _ai_image.predict(content)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return ImageAnalyzeResponse(
        is_ai_generated=result["is_ai_generated"],
        confidence=result["confidence"],
        details=result.get("details", {}),
        processing_time_ms=round(elapsed_ms, 2),
    )


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(
        status="ok",
        models_loaded={
            "deepfake": _deepfake.is_loaded if _deepfake else False,
            "voice_clone": _voice_clone.is_loaded if _voice_clone else False,
            "ai_image": _ai_image.is_loaded if _ai_image else False,
        },
        device=Config.resolve_device(),
    )


# ---------------------------------------------------------------------------
# Standalone entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=Config.HOST,
        port=Config.PORT,
        reload=False,
    )
