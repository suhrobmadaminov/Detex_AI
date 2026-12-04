"""
Detex — Account Celery Tasks.

Async tasks for sending verification emails, password reset emails,
welcome emails, and cleanup of expired tokens.
"""

from __future__ import annotations

import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger('apps')


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_verification_email(self, user_id: str, token: str) -> None:
    """
    Send email verification link to the user.

    Args:
        user_id: UUID of the user.
        token: Verification token string.
    """
    try:
        from .models import User
        user = User.objects.get(id=user_id)

        verification_url = f'{settings.FRONTEND_URL}/verify-email/{token}'

        subject = 'Verify your email — Detex'
        message = (
            f'Hi {user.display_name},\n\n'
            f'Welcome to Detex! Please verify your email address by clicking the link below:\n\n'
            f'{verification_url}\n\n'
            f'This link expires in 24 hours.\n\n'
            f'If you did not create an account, you can safely ignore this email.\n\n'
            f'— The Detex Team'
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        logger.info('Verification email sent to: %s', user.email)

    except Exception as exc:
        logger.error('Failed to send verification email to user %s: %s', user_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_password_reset_email(self, user_id: str, token: str) -> None:
    """
    Send password reset link to the user.

    Args:
        user_id: UUID of the user.
        token: Password reset token string.
    """
    try:
        from .models import User
        user = User.objects.get(id=user_id)

        reset_url = f'{settings.FRONTEND_URL}/reset-password/{token}'

        subject = 'Reset your password — Detex'
        message = (
            f'Hi {user.display_name},\n\n'
            f'You requested a password reset. Click the link below to set a new password:\n\n'
            f'{reset_url}\n\n'
            f'This link expires in 1 hour.\n\n'
            f'If you did not request this, you can safely ignore this email.\n\n'
            f'— The Detex Team'
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        logger.info('Password reset email sent to: %s', user.email)

    except Exception as exc:
        logger.error('Failed to send password reset email to user %s: %s', user_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_welcome_email(self, user_id: str) -> None:
    """
    Send welcome email to newly registered user.

    Args:
        user_id: UUID of the user.
    """
    try:
        from .models import User
        user = User.objects.get(id=user_id)

        subject = 'Welcome to Detex — The Gold Standard in AI Detection'
        message = (
            f'Hi {user.display_name},\n\n'
            f'Welcome to Detex! 🎉\n\n'
            f'You now have access to the most advanced AI detection platform:\n\n'
            f'• 5-layer ensemble AI detection with 99%+ accuracy\n'
            f'• Sentence-level and word-level highlighting\n'
            f'• Support for English, Russian, and Uzbek\n\n'
            f'Your free plan includes:\n'
            f'• 5 scans per day\n'
            f'• 10,000 words per month\n'
            f'• Basic sentence highlighting\n\n'
            f'Upgrade to Pro for unlimited scans, humanizer, and more:\n'
            f'{settings.FRONTEND_URL}/pricing\n\n'
            f'Start scanning: {settings.FRONTEND_URL}/scan\n\n'
            f'— The Detex Team'
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        logger.info('Welcome email sent to: %s', user.email)

    except Exception as exc:
        logger.error('Failed to send welcome email to user %s: %s', user_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=1)
def cleanup_expired_tokens(self) -> None:
    """
    Delete expired and used verification and password reset tokens.

    Scheduled to run daily via Celery Beat.
    """
    from .models import EmailVerificationToken, PasswordResetToken

    now = timezone.now()

    expired_verifications = EmailVerificationToken.objects.filter(
        expires_at__lt=now,
    ).delete()

    expired_resets = PasswordResetToken.objects.filter(
        expires_at__lt=now,
    ).delete()

    used_verifications = EmailVerificationToken.objects.filter(
        is_used=True,
        created_at__lt=now - timezone.timedelta(days=7),
    ).delete()

    used_resets = PasswordResetToken.objects.filter(
        is_used=True,
        created_at__lt=now - timezone.timedelta(days=7),
    ).delete()

    logger.info(
        'Token cleanup: expired_verify=%s, expired_reset=%s, used_verify=%s, used_reset=%s',
        expired_verifications[0],
        expired_resets[0],
        used_verifications[0],
        used_resets[0],
    )
