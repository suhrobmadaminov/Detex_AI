"""
Detex — Model Mixins.

Reusable abstract model mixins for UUID primary keys and timestamps.
"""

from __future__ import annotations

import uuid

from django.db import models


class UUIDPrimaryKeyMixin(models.Model):
    """Abstract mixin that provides a UUID4 primary key."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Unique identifier (UUID4).',
    )

    class Meta:
        abstract = True


class TimestampMixin(models.Model):
    """Abstract mixin that adds created_at and updated_at timestamps."""

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text='When this record was created.',
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text='When this record was last updated.',
    )

    class Meta:
        abstract = True
        ordering = ['-created_at']
