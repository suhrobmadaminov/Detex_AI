"""Pydantic v2 request / response schemas for the Media Analysis service."""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Video (deepfake) analysis
# ---------------------------------------------------------------------------

class VideoAnalyzeResponse(BaseModel):
    """Result of deepfake video analysis."""

    is_deepfake: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    frames_analyzed: int
    face_detected: bool
    details: dict = Field(default_factory=dict)
    processing_time_ms: float


# ---------------------------------------------------------------------------
# Audio (voice clone) analysis
# ---------------------------------------------------------------------------

class AudioAnalyzeResponse(BaseModel):
    """Result of voice-clone audio analysis."""

    is_cloned: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    duration_seconds: float
    details: dict = Field(default_factory=dict)
    processing_time_ms: float


# ---------------------------------------------------------------------------
# Image (AI-generated) analysis
# ---------------------------------------------------------------------------

class ImageAnalyzeResponse(BaseModel):
    """Result of AI-generated image analysis."""

    is_ai_generated: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    details: dict = Field(default_factory=dict)
    processing_time_ms: float


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str
    models_loaded: dict[str, bool]
    device: str
