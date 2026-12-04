"""
Detex -- API Keys Models.

Models for API key management, authentication, and usage tracking.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import ClassVar

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class APIKey(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents an API key for programmatic access to Detex services.

    Keys are stored as SHA-256 hashes. The full key is only shown once
    at creation time. Lookup is optimized via an 8-character prefix index.

    Usage::

        full_key, hashed = APIKey.generate_key()
        api_key = APIKey.objects.create(
            user=user, name="My Key",
            prefix=full_key[:8], hashed_key=hashed,
        )
    """

    KEY_LENGTH: ClassVar[int] = 48
    PREFIX_LENGTH: ClassVar[int] = 8

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_keys',
        db_index=True,
        help_text='The user who owns this API key.',
    )
    name = models.CharField(
        max_length=255,
        help_text='A descriptive name for this API key.',
    )
    prefix = models.CharField(
        max_length=8,
        db_index=True,
        help_text='First 8 characters of the key for lookup optimization.',
    )
    hashed_key = models.CharField(
        max_length=64,
        help_text='SHA-256 hash of the full API key.',
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text='Whether this key is currently active.',
    )
    last_used_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp of the last API request with this key.',
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Optional expiration timestamp. Null means no expiry.',
    )

    class Meta:
        db_table = 'api_keys_apikey'
        verbose_name = 'API Key'
        verbose_name_plural = 'API Keys'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['prefix', 'is_active'],
                name='idx_apikey_prefix_active',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.name} ({self.prefix}...)'

    @classmethod
    def generate_key(cls) -> tuple[str, str]:
        """
        Generate a new API key and its SHA-256 hash.

        Returns:
            Tuple of (full_key, hashed_key). The full key starts with
            'dtx_' prefix for easy identification.
        """
        raw_key = secrets.token_urlsafe(cls.KEY_LENGTH)
        full_key = f'dtx_{raw_key}'
        hashed = hashlib.sha256(full_key.encode()).hexdigest()
        return full_key, hashed

    @classmethod
    def hash_key(cls, key: str) -> str:
        """Compute SHA-256 hash of a key string."""
        return hashlib.sha256(key.encode()).hexdigest()

    def save(self, *args, **kwargs) -> None:
        """Auto-generate prefix from hashed_key if not set."""
        if not self.prefix and self.hashed_key:
            # Prefix is set during creation from the full key,
            # but as fallback use first 8 chars of hash
            self.prefix = self.hashed_key[:self.PREFIX_LENGTH]
        super().save(*args, **kwargs)

    @property
    def is_expired(self) -> bool:
        """Check whether this key has expired."""
        if self.expires_at is None:
            return False
        return timezone.now() >= self.expires_at

    @property
    def is_valid(self) -> bool:
        """Check whether this key is both active and not expired."""
        return self.is_active and not self.is_expired

    def record_usage(self) -> None:
        """Update the last_used_at timestamp."""
        self.last_used_at = timezone.now()
        self.save(update_fields=['last_used_at'])


class APIUsageLog(UUIDPrimaryKeyMixin):
    """
    Logs individual API requests made with a specific API key.

    Used for rate limiting, analytics, and abuse detection.
    """

    api_key = models.ForeignKey(
        APIKey,
        on_delete=models.CASCADE,
        related_name='usage_logs',
        db_index=True,
        help_text='The API key used for this request.',
    )
    endpoint = models.CharField(
        max_length=500,
        help_text='The API endpoint that was called.',
    )
    method = models.CharField(
        max_length=10,
        help_text='HTTP method (GET, POST, etc.).',
    )
    status_code = models.PositiveIntegerField(
        help_text='HTTP response status code.',
    )
    response_time_ms = models.PositiveIntegerField(
        default=0,
        help_text='Response time in milliseconds.',
    )
    ip_address = models.GenericIPAddressField(
        help_text='Client IP address.',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text='When this request was made.',
    )

    class Meta:
        db_table = 'api_keys_usage_log'
        verbose_name = 'API Usage Log'
        verbose_name_plural = 'API Usage Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['api_key', '-created_at'],
                name='idx_usage_key_created',
            ),
            models.Index(
                fields=['endpoint', '-created_at'],
                name='idx_usage_endpoint_created',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.method} {self.endpoint} [{self.status_code}] - {self.created_at}'
