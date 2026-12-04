"""
Detex ML Detection Service — Pydantic Schemas.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class DetectionRequest(BaseModel):
    """Request schema for the /predict endpoint."""
    text: str = Field(..., min_length=10, max_length=500_000)
    language: str = Field(default='auto', max_length=10)
    layers: list[str] = Field(default=['statistical', 'classifier'])


class WindowDict(BaseModel):
    """Structure of a single sliding window passed to the classifier."""
    text: str = Field(..., min_length=1, max_length=100_000)
    start: int | None = Field(default=None, ge=0, description="Start character offset")
    end: int | None = Field(default=None, ge=0, description="End character offset")


class WindowRequest(BaseModel):
    """Request for classifier prediction on sliding windows."""
    windows: list[WindowDict] = Field(...)
    language: str = Field(default='en', max_length=10)

    @field_validator("windows")
    @classmethod
    def windows_not_empty(cls, v: list[WindowDict]) -> list[WindowDict]:
        if len(v) == 0:
            raise ValueError("windows list must not be empty")
        return v


class SentenceRequest(BaseModel):
    """Request for statistical analysis."""
    text: str = Field(..., max_length=500_000)
    sentences: list[str] = Field(...)


class LayerResult(BaseModel):
    """Result from a single detection layer."""
    ai_probability: float = Field(ge=0.0, le=1.0)
    details: dict = Field(default_factory=dict)


class DetectionResponse(BaseModel):
    """Full detection response."""
    statistical: LayerResult | None = None
    classifier: LayerResult | None = None
    binoculars: LayerResult | None = None
    paraphrase: LayerResult | None = None
    window_scores: list[float] = Field(default_factory=list)
    processing_time_ms: int = 0


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    gpu_available: bool
    models_loaded: int
    device: str
