"""Pydantic v2 request / response schemas for the Humanizer service."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

# Maximum byte size accepted for the text field (approx. 200 KB)
_MAX_TEXT_BYTES: int = 200_000

# Allowed readability levels
_VALID_READABILITY = {"simple", "high_school", "college", "academic"}

# Allowed purpose values
_VALID_PURPOSE = {"essay", "email", "blog", "academic", "creative", "general"}


class HumanizeRequest(BaseModel):
    """Incoming humanization request."""

    text: str = Field(..., min_length=1, max_length=50_000, description="Text to humanize")
    language: str = Field(default="en", max_length=10, description="ISO-639-1 language code")
    readability: str = Field(
        default="college",
        description="Target readability level (e.g. simple, high_school, college, academic)",
    )
    purpose: str = Field(
        default="general",
        description="Writing purpose (e.g. essay, email, blog, academic, creative)",
    )
    intensity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="How aggressively to rewrite (0 = minimal, 1 = heavy)",
    )
    style_embedding: list[float] | None = Field(
        default=None,
        description="Optional style vector to guide generation",
    )

    @field_validator("text")
    @classmethod
    def text_not_too_large_in_bytes(cls, v: str) -> str:
        byte_len = len(v.encode("utf-8"))
        if byte_len > _MAX_TEXT_BYTES:
            raise ValueError(
                f"Text exceeds maximum size of {_MAX_TEXT_BYTES} bytes "
                f"(got {byte_len} bytes)"
            )
        return v

    @field_validator("readability")
    @classmethod
    def readability_must_be_valid(cls, v: str) -> str:
        if v not in _VALID_READABILITY:
            raise ValueError(
                f"Invalid readability '{v}'. Must be one of: {sorted(_VALID_READABILITY)}"
            )
        return v

    @field_validator("purpose")
    @classmethod
    def purpose_must_be_valid(cls, v: str) -> str:
        if v not in _VALID_PURPOSE:
            raise ValueError(
                f"Invalid purpose '{v}'. Must be one of: {sorted(_VALID_PURPOSE)}"
            )
        return v

    @field_validator("style_embedding")
    @classmethod
    def style_embedding_size_check(cls, v: list[float] | None) -> list[float] | None:
        if v is not None and len(v) > 2048:
            raise ValueError(
                f"style_embedding too large ({len(v)} floats). Maximum is 2048."
            )
        return v


class HumanizeResponse(BaseModel):
    """Humanization result."""

    humanized_text: str
    meaning_preservation: float = Field(
        ..., ge=0.0, le=1.0, description="Cosine similarity between original and rewritten text"
    )
    processing_time_ms: float


class HealthResponse(BaseModel):
    """Health-check payload."""

    status: str
    model_loaded: bool
    device: str
