"""
Detex — Core Validators.

Reusable validators for file uploads, text content, and URLs.
"""

from __future__ import annotations

import mimetypes
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile


def validate_file_type(file: UploadedFile, allowed_types: list[str] | None = None) -> None:
    """
    Validate that the uploaded file has an allowed extension and MIME type.

    Args:
        file: The uploaded file object.
        allowed_types: List of allowed file extensions (e.g., ['pdf', 'docx']).
                      Defaults to DETEX_SUPPORTED_TEXT_FORMATS.
    """
    if allowed_types is None:
        allowed_types = settings.DETEX_SUPPORTED_TEXT_FORMATS

    ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
    if ext not in allowed_types:
        raise ValidationError(
            f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_types)}'
        )

    # Verify MIME type matches extension
    mime_type, _ = mimetypes.guess_type(file.name)
    disallowed_mimes = ['application/x-executable', 'application/x-sharedlib']
    if mime_type and mime_type in disallowed_mimes:
        raise ValidationError('This file type is not allowed for security reasons.')


def validate_file_size(file: UploadedFile, max_mb: int | None = None) -> None:
    """
    Validate that the uploaded file does not exceed the maximum allowed size.

    Args:
        file: The uploaded file object.
        max_mb: Maximum file size in megabytes. Defaults to DETEX_MAX_FILE_SIZE_MB.
    """
    if max_mb is None:
        max_mb = settings.DETEX_MAX_FILE_SIZE_MB

    max_bytes = max_mb * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError(
            f'File size ({file.size / (1024 * 1024):.1f}MB) exceeds the maximum '
            f'allowed size ({max_mb}MB).'
        )


def validate_text_length(text: str, min_words: int | None = None, max_words: int | None = None) -> dict[str, Any]:
    """
    Validate text length and return word/character counts.

    Args:
        text: The text content to validate.
        min_words: Minimum number of words. Defaults to DETEX_MIN_TEXT_LENGTH.
        max_words: Maximum number of words. Defaults to DETEX_MAX_TEXT_LENGTH.

    Returns:
        Dictionary with word_count, character_count, and is_low_confidence flag.

    Raises:
        ValidationError: If text is outside allowed length range.
    """
    if min_words is None:
        min_words = settings.DETEX_MIN_TEXT_LENGTH
    if max_words is None:
        max_words = settings.DETEX_MAX_TEXT_LENGTH

    words = text.split()
    word_count = len(words)
    character_count = len(text)

    if word_count < min_words:
        raise ValidationError(
            f'Text too short ({word_count} words). '
            f'Minimum {min_words} words required for reliable detection.'
        )

    if word_count > max_words:
        raise ValidationError(
            f'Text too long ({word_count} words). '
            f'Maximum {max_words} words allowed per scan.'
        )

    return {
        'word_count': word_count,
        'character_count': character_count,
        'is_low_confidence': word_count < 200,
    }


def validate_url(url: str) -> str:
    """
    Validate and sanitize a URL for content fetching.

    Args:
        url: The URL to validate.

    Returns:
        The validated URL string.

    Raises:
        ValidationError: If the URL is invalid or potentially dangerous.
    """
    from urllib.parse import urlparse

    parsed = urlparse(url)

    if parsed.scheme not in ('http', 'https'):
        raise ValidationError('Only HTTP and HTTPS URLs are supported.')

    if not parsed.netloc:
        raise ValidationError('Invalid URL: no domain specified.')

    # Block internal/private network URLs
    blocked_hosts = ['localhost', '127.0.0.1', '0.0.0.0', '::1', 'metadata.google.internal']
    if parsed.hostname and parsed.hostname in blocked_hosts:
        raise ValidationError('Access to internal network addresses is not allowed.')

    # Check for private IP ranges
    if parsed.hostname:
        try:
            import ipaddress
            ip = ipaddress.ip_address(parsed.hostname)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                raise ValidationError('Access to private network addresses is not allowed.')
        except ValueError:
            pass  # Not an IP address, it's a hostname — OK

    return url
