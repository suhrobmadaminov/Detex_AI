"""
Detex — User and Profile Models.

Custom User model with email-based authentication, OAuth fields,
and plan-related tracking. Profile stores additional user preferences.
StyleFingerprint stores the user's writing style analysis.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin

from .managers import CustomUserManager


class User(AbstractBaseUser, PermissionsMixin, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Custom User model for Detex.

    Uses email as the unique identifier instead of username.
    Supports Google OAuth and Telegram Login authentication.
    """

    # Core fields
    email = models.EmailField(
        unique=True,
        db_index=True,
        help_text='Primary email address, used for login.',
    )
    username = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
        help_text='Optional username for display.',
    )
    full_name = models.CharField(
        max_length=150,
        blank=True,
        default='',
        help_text='Full display name.',
    )
    avatar = models.ImageField(
        upload_to='avatars/%Y/%m/',
        null=True,
        blank=True,
        help_text='Profile avatar image.',
    )

    # OAuth fields
    google_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text='Google OAuth subject ID.',
    )
    telegram_id = models.BigIntegerField(
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text='Telegram user ID.',
    )

    # Status flags
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superadmin = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Detex Superadmin with full system access.',
    )
    is_blocked = models.BooleanField(
        default=False,
        help_text='Whether the user account is blocked.',
    )
    blocked_reason = models.TextField(
        blank=True,
        default='',
        help_text='Reason for blocking the account.',
    )
    is_email_verified = models.BooleanField(
        default=False,
        help_text='Whether the email address has been verified.',
    )

    # Preferences
    language = models.CharField(
        max_length=5,
        default='en',
        choices=[('en', 'English'), ('ru', 'Русский'), ('uz', "O'zbekcha")],
        help_text='Preferred UI language.',
    )
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        help_text='User timezone for date/time display.',
    )

    # Usage tracking
    total_scans = models.PositiveIntegerField(
        default=0,
        help_text='Lifetime total number of scans.',
    )
    total_humanizations = models.PositiveIntegerField(
        default=0,
        help_text='Lifetime total number of humanizations.',
    )
    last_scan_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp of the most recent scan.',
    )
    last_login_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp of the most recent login.',
    )
    login_count = models.PositiveIntegerField(
        default=0,
        help_text='Total number of logins.',
    )

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'accounts_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email'], name='idx_user_email'),
            models.Index(fields=['-created_at'], name='idx_user_created'),
            models.Index(fields=['is_active', 'is_blocked'], name='idx_user_status'),
        ]

    def __str__(self) -> str:
        return self.full_name or self.email

    @property
    def display_name(self) -> str:
        """Return the best available display name."""
        return self.full_name or self.username or self.email.split('@')[0]


class Profile(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Extended user profile with additional fields.

    Created automatically via signal when a User is created.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    bio = models.TextField(
        blank=True,
        default='',
        max_length=500,
        help_text='Short user biography.',
    )
    organization = models.CharField(
        max_length=200,
        blank=True,
        default='',
        help_text='Organization or company name.',
    )
    role = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text='Role within the organization.',
    )
    website = models.URLField(
        blank=True,
        default='',
        help_text='Personal or organization website.',
    )
    country = models.CharField(
        max_length=2,
        blank=True,
        default='',
        help_text='ISO 3166-1 alpha-2 country code.',
    )

    class Meta:
        db_table = 'accounts_profile'
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'

    def __str__(self) -> str:
        return f'Profile of {self.user}'


class StyleFingerprint(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    User's writing style fingerprint for personalized humanization.

    Stores analyzed metrics and a style embedding vector extracted
    from the user's uploaded text samples.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='style_fingerprint',
    )
    sample_texts = models.JSONField(
        default=list,
        help_text='List of original text samples provided by the user.',
    )
    avg_sentence_length = models.FloatField(
        default=0.0,
        help_text='Average sentence length in words.',
    )
    sentence_length_std = models.FloatField(
        default=0.0,
        help_text='Standard deviation of sentence lengths.',
    )
    vocabulary_richness = models.FloatField(
        default=0.0,
        help_text='Type-Token Ratio (TTR) of vocabulary.',
    )
    avg_word_length = models.FloatField(
        default=0.0,
        help_text='Average word length in characters.',
    )
    favorite_transitions = models.JSONField(
        default=list,
        help_text='Most frequently used transition words/phrases.',
    )
    formality_level = models.FloatField(
        default=0.5,
        help_text='Formality score from 0.0 (informal) to 1.0 (formal).',
    )
    passive_voice_ratio = models.FloatField(
        default=0.0,
        help_text='Ratio of passive voice constructions.',
    )
    style_embedding = models.JSONField(
        default=list,
        help_text='768-dimensional style embedding vector from Sentence-BERT.',
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this fingerprint is active for humanization.',
    )

    class Meta:
        db_table = 'accounts_style_fingerprint'
        verbose_name = 'Style Fingerprint'
        verbose_name_plural = 'Style Fingerprints'

    def __str__(self) -> str:
        return f'StyleFingerprint of {self.user}'


class EmailVerificationToken(UUIDPrimaryKeyMixin):
    """Token for verifying a user's email address."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='email_verification_tokens',
    )
    token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = 'accounts_email_verification_token'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'EmailVerification for {self.user.email}'

    @property
    def is_expired(self) -> bool:
        from django.utils import timezone
        return timezone.now() > self.expires_at


class PasswordResetToken(UUIDPrimaryKeyMixin):
    """Token for resetting a user's password."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_tokens',
    )
    token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = 'accounts_password_reset_token'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'PasswordReset for {self.user.email}'

    @property
    def is_expired(self) -> bool:
        from django.utils import timezone
        return timezone.now() > self.expires_at
