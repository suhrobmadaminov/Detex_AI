"""
Detex — Account Validators.

Custom validators for password strength, username format, and avatar files.
"""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile


def validate_password_strength(password: str) -> None:
    """
    Validate that a password meets Detex strength requirements.

    Requirements:
    - At least 8 characters long
    - Contains at least one uppercase letter
    - Contains at least one lowercase letter
    - Contains at least one digit
    """
    if len(password) < 8:
        raise ValidationError('Password must be at least 8 characters long.')
    if not re.search(r'[A-Z]', password):
        raise ValidationError('Password must contain at least one uppercase letter.')
    if not re.search(r'[a-z]', password):
        raise ValidationError('Password must contain at least one lowercase letter.')
    if not re.search(r'\d', password):
        raise ValidationError('Password must contain at least one digit.')


def validate_username_format(username: str) -> None:
    """
    Validate username format.

    Requirements:
    - 3-50 characters
    - Only letters, numbers, underscores, and hyphens
    - Must start with a letter
    """
    if len(username) < 3:
        raise ValidationError('Username must be at least 3 characters long.')
    if len(username) > 50:
        raise ValidationError('Username must be at most 50 characters long.')
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', username):
        raise ValidationError(
            'Username must start with a letter and contain only '
            'letters, numbers, underscores, and hyphens.'
        )

    # Reserved usernames
    reserved = {
        'admin', 'administrator', 'root', 'superadmin', 'detex',
        'support', 'help', 'api', 'system', 'null', 'undefined',
        'moderator', 'mod', 'staff', 'official',
    }
    if username.lower() in reserved:
        raise ValidationError('This username is reserved and cannot be used.')


def validate_avatar_file(file: UploadedFile) -> None:
    """
    Validate avatar image file.

    Requirements:
    - Must be JPEG, PNG, or WebP
    - Maximum 5MB
    """
    allowed_types = ['image/jpeg', 'image/png', 'image/webp']
    max_size = 5 * 1024 * 1024  # 5MB

    if file.content_type not in allowed_types:
        raise ValidationError(
            f'Invalid image format: {file.content_type}. '
            f'Allowed: JPEG, PNG, WebP.'
        )

    if file.size > max_size:
        raise ValidationError(
            f'Avatar file too large ({file.size / (1024 * 1024):.1f}MB). '
            f'Maximum size: 5MB.'
        )
