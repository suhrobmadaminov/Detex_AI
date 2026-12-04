"""
Detex — Core Utilities.

Common utility functions used across the application.
"""

from __future__ import annotations

import hashlib
import secrets
import string
import uuid
from typing import Any


def generate_uuid() -> uuid.UUID:
    """Generate a new UUID4."""
    return uuid.uuid4()


def generate_random_string(length: int = 32) -> str:
    """Generate a cryptographically secure random string of the specified length."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def compute_sha256(data: str | bytes) -> str:
    """Compute SHA-256 hash of the given data."""
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def format_file_size(size_bytes: int) -> str:
    """Format a file size in bytes to a human-readable string."""
    if size_bytes < 1024:
        return f'{size_bytes} B'
    elif size_bytes < 1024 * 1024:
        return f'{size_bytes / 1024:.1f} KB'
    elif size_bytes < 1024 * 1024 * 1024:
        return f'{size_bytes / (1024 * 1024):.1f} MB'
    else:
        return f'{size_bytes / (1024 * 1024 * 1024):.1f} GB'


def truncate_text(text: str, max_length: int = 200, suffix: str = '...') -> str:
    """Truncate text to max_length characters, adding a suffix if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)].rsplit(' ', 1)[0] + suffix


def get_client_ip(request: Any) -> str:
    """Extract the client IP address from a Django request, respecting proxy headers."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    x_real_ip = request.META.get('HTTP_X_REAL_IP')
    if x_real_ip:
        return x_real_ip
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


def split_into_sentences(text: str) -> list[str]:
    """
    Split text into sentences using a simple rule-based approach.

    For production, use spaCy for more accurate sentence splitting,
    but this provides a fast fallback.
    """
    try:
        import spacy
        nlp = spacy.blank('en')
        nlp.add_pipe('sentencizer')
        doc = nlp(text)
        return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    except (ImportError, OSError):
        # Fallback to simple regex-based splitting
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
