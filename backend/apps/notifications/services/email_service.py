"""
Detex — Email Notification Service.

Sends transactional emails using Django's email backend with HTML templates.
Provides methods for verification, password reset, welcome, scan results,
usage warnings, and invoice emails.
"""

from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger('apps')


class EmailService:
    """
    High-level email dispatch service for Detex notifications.

    All methods accept the target user's email and relevant context,
    render an HTML template, and send via Django's configured email backend.
    """

    DEFAULT_FROM_EMAIL: str = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@detex.uz')
    SITE_NAME: str = getattr(settings, 'SITE_NAME', 'Detex')
    FRONTEND_URL: str = getattr(settings, 'FRONTEND_URL', 'https://detex.uz')

    def send_verification(self, to_email: str, verification_url: str) -> None:
        """
        Send an email verification link to a newly registered user.

        Args:
            to_email: Recipient email address.
            verification_url: Full URL the user should click to verify.
        """
        context = {
            'verification_url': verification_url,
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
        }
        self._send(
            to_email=to_email,
            subject=f'{self.SITE_NAME} — Verify your email address',
            template_name='notifications/email/verification.html',
            context=context,
        )

    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        """
        Send a password reset link.

        Args:
            to_email: Recipient email address.
            reset_url: Full URL for the password reset page.
        """
        context = {
            'reset_url': reset_url,
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
        }
        self._send(
            to_email=to_email,
            subject=f'{self.SITE_NAME} — Reset your password',
            template_name='notifications/email/password_reset.html',
            context=context,
        )

    def send_welcome(self, to_email: str, user_name: str) -> None:
        """
        Send a welcome email after successful registration and verification.

        Args:
            to_email: Recipient email address.
            user_name: Display name or email prefix for personalisation.
        """
        context = {
            'user_name': user_name,
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
            'dashboard_url': f'{self.FRONTEND_URL}/dashboard',
        }
        self._send(
            to_email=to_email,
            subject=f'Welcome to {self.SITE_NAME}!',
            template_name='notifications/email/welcome.html',
            context=context,
        )

    def send_scan_complete(self, user: Any, scan_result: dict[str, Any]) -> None:
        """
        Notify the user that their scan has completed.

        Args:
            user: User model instance.
            scan_result: Dict containing scan_id, classification, ai_percentage, etc.
        """
        context = {
            'user_name': getattr(user, 'full_name', user.email),
            'scan_id': scan_result.get('scan_id', ''),
            'classification': scan_result.get('classification', 'unknown'),
            'ai_percentage': scan_result.get('ai_percentage', 0),
            'scan_url': f'{self.FRONTEND_URL}/scans/{scan_result.get("scan_id", "")}',
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
        }
        self._send(
            to_email=user.email,
            subject=f'{self.SITE_NAME} — Scan Complete',
            template_name='notifications/email/scan_complete.html',
            context=context,
        )

    def send_usage_warning(
        self,
        user: Any,
        action: str,
        used: int,
        limit: int,
    ) -> None:
        """
        Warn a user that they are approaching or have reached a usage limit.

        Args:
            user: User model instance.
            action: The usage action (e.g. 'scan', 'humanize').
            used: Number of actions used so far.
            limit: Maximum allowed actions for the current billing period.
        """
        percentage = round((used / limit) * 100, 1) if limit > 0 else 100
        context = {
            'user_name': getattr(user, 'full_name', user.email),
            'action': action,
            'used': used,
            'limit': limit,
            'percentage': percentage,
            'upgrade_url': f'{self.FRONTEND_URL}/pricing',
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
        }
        self._send(
            to_email=user.email,
            subject=f'{self.SITE_NAME} — Usage limit warning ({percentage}% used)',
            template_name='notifications/email/usage_warning.html',
            context=context,
        )

    def send_invoice(self, user: Any, invoice: dict[str, Any]) -> None:
        """
        Send an invoice or payment receipt email.

        Args:
            user: User model instance.
            invoice: Dict containing invoice_id, amount, currency, plan_name, date, etc.
        """
        context = {
            'user_name': getattr(user, 'full_name', user.email),
            'invoice_id': invoice.get('invoice_id', ''),
            'amount': invoice.get('amount', '0.00'),
            'currency': invoice.get('currency', 'USD'),
            'plan_name': invoice.get('plan_name', ''),
            'date': invoice.get('date', ''),
            'billing_url': f'{self.FRONTEND_URL}/billing',
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
        }
        self._send(
            to_email=user.email,
            subject=f'{self.SITE_NAME} — Invoice #{invoice.get("invoice_id", "")}',
            template_name='notifications/email/invoice.html',
            context=context,
        )

    def send_generic(
        self,
        to_email: str,
        subject: str,
        template_context: dict[str, Any],
    ) -> None:
        """
        Send a generic notification email using a default template.

        This is the fallback used by Celery tasks that need a simple message.

        Args:
            to_email: Recipient email address.
            subject: Email subject line.
            template_context: Context dict rendered into the generic template.
        """
        context = {
            'site_name': self.SITE_NAME,
            'frontend_url': self.FRONTEND_URL,
            **template_context,
        }
        self._send(
            to_email=to_email,
            subject=subject,
            template_name='notifications/email/generic.html',
            context=context,
        )

    def _send(
        self,
        to_email: str,
        subject: str,
        template_name: str,
        context: dict[str, Any],
    ) -> None:
        """
        Internal helper that renders an HTML template and sends the email.

        Falls back to a plain-text version derived by stripping HTML tags.
        If the template does not exist, sends the context values as plain text.

        Args:
            to_email: Recipient email address.
            subject: Email subject line.
            template_name: Path to the Django HTML template.
            context: Template rendering context.
        """
        try:
            html_message = render_to_string(template_name, context)
        except Exception:
            logger.warning(
                'Email template %s not found, using fallback plain text.',
                template_name,
            )
            html_message = self._fallback_html(context)

        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=self.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info('Email sent to %s: %s', to_email, subject)

    @staticmethod
    def _fallback_html(context: dict[str, Any]) -> str:
        """Build minimal HTML when the template is missing."""
        # Keys to exclude from the body (already used structurally)
        _skip_keys = {'site_name', 'frontend_url'}
        title = context.get('subject', context.get('site_name', 'Detex'))
        body_parts = []
        for key, value in context.items():
            if key in _skip_keys:
                continue
            body_parts.append(f'<p><strong>{key}:</strong> {value}</p>')
        body = '\n'.join(body_parts) or '<p>You have a new notification from Detex.</p>'

        site_name = context.get('site_name', 'Detex')
        frontend_url = context.get('frontend_url', '')
        footer = (
            f'<hr><p style="color:#777;font-size:0.9em;">'
            f'<a href="{frontend_url}">{site_name}</a></p>'
        )
        return (
            f'<html><head><meta charset="utf-8"></head>'
            f'<body><h2>{title}</h2>{body}{footer}</body></html>'
        )
