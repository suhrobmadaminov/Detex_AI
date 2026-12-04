"""
Detex — Accounts Task Tests.

Tests for email-related Celery tasks using Django's test email backend.
"""

from django.core import mail
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.accounts.tasks import (
    send_password_reset_email,
    send_verification_email,
    send_welcome_email,
)


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    FRONTEND_URL='https://test.detex.ai',
    DEFAULT_FROM_EMAIL='noreply@detex.ai',
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class SendVerificationEmailTests(TestCase):
    """Tests for the send_verification_email task."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='verify@example.com',
            password='Pass1234!',
            full_name='Verify User',
        )

    def test_sends_one_email(self):
        """Task should send exactly one email."""
        send_verification_email(str(self.user.id), 'test-token-abc')
        self.assertEqual(len(mail.outbox), 1)

    def test_correct_subject(self):
        """Email should have the correct subject line."""
        send_verification_email(str(self.user.id), 'test-token-abc')
        self.assertEqual(mail.outbox[0].subject, 'Verify your email — Detex')

    def test_correct_recipient(self):
        """Email should be sent to the user's email address."""
        send_verification_email(str(self.user.id), 'test-token-abc')
        self.assertIn('verify@example.com', mail.outbox[0].to)

    def test_contains_verification_url(self):
        """Email body should contain the verification URL with the token."""
        send_verification_email(str(self.user.id), 'my-special-token')
        body = mail.outbox[0].body
        self.assertIn('https://test.detex.ai/verify-email/my-special-token', body)


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    FRONTEND_URL='https://test.detex.ai',
    DEFAULT_FROM_EMAIL='noreply@detex.ai',
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class SendPasswordResetEmailTests(TestCase):
    """Tests for the send_password_reset_email task."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='reset@example.com',
            password='Pass1234!',
            full_name='Reset User',
        )

    def test_sends_one_email(self):
        """Task should send exactly one email."""
        send_password_reset_email(str(self.user.id), 'reset-token-xyz')
        self.assertEqual(len(mail.outbox), 1)

    def test_correct_subject(self):
        """Email should have the password reset subject."""
        send_password_reset_email(str(self.user.id), 'reset-token-xyz')
        self.assertEqual(mail.outbox[0].subject, 'Reset your password — Detex')

    def test_correct_recipient(self):
        """Email should be sent to the user's email address."""
        send_password_reset_email(str(self.user.id), 'reset-token-xyz')
        self.assertIn('reset@example.com', mail.outbox[0].to)

    def test_contains_reset_url(self):
        """Email body should contain the reset URL with the token."""
        send_password_reset_email(str(self.user.id), 'my-reset-token')
        body = mail.outbox[0].body
        self.assertIn('https://test.detex.ai/reset-password/my-reset-token', body)


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    FRONTEND_URL='https://test.detex.ai',
    DEFAULT_FROM_EMAIL='noreply@detex.ai',
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class SendWelcomeEmailTests(TestCase):
    """Tests for the send_welcome_email task."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='welcome@example.com',
            password='Pass1234!',
            full_name='Welcome User',
        )

    def test_sends_one_email(self):
        """Task should send exactly one email."""
        send_welcome_email(str(self.user.id))
        self.assertEqual(len(mail.outbox), 1)

    def test_correct_subject(self):
        """Email should have the welcome subject."""
        send_welcome_email(str(self.user.id))
        self.assertIn('Welcome to Detex', mail.outbox[0].subject)

    def test_correct_recipient(self):
        """Email should be sent to the user's email address."""
        send_welcome_email(str(self.user.id))
        self.assertIn('welcome@example.com', mail.outbox[0].to)
