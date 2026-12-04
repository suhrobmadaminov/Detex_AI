"""
Detex — Billing Webhook Tests.

Tests for stripe_webhook_view with mocked payload and signature.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient


class StripeWebhookViewTests(TestCase):
    """Tests for the stripe_webhook_view."""

    def setUp(self):
        """Create API client."""
        self.client = APIClient()
        self.url = '/api/v1/billing/webhook/stripe/'

    @patch('apps.billing.webhooks.StripeService')
    def test_valid_webhook_returns_200(self, MockStripeService):
        """Valid webhook with correct signature should return 200."""
        mock_service = MockStripeService.return_value
        mock_service.process_webhook.return_value = {
            'status': 'processed',
            'event_type': 'invoice.paid',
        }

        response = self.client.post(
            self.url,
            data=b'{"type": "invoice.paid"}',
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='sig_test_valid',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'processed')

    @patch('apps.billing.webhooks.StripeService')
    def test_invalid_signature_returns_400(self, MockStripeService):
        """Invalid webhook signature should return 400."""
        mock_service = MockStripeService.return_value
        mock_service.process_webhook.side_effect = ValueError('Invalid Stripe webhook signature')

        response = self.client.post(
            self.url,
            data=b'{"type": "invoice.paid"}',
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='sig_test_invalid',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    @patch('apps.billing.webhooks.StripeService')
    def test_processing_error_returns_500(self, MockStripeService):
        """Processing error should return 500."""
        mock_service = MockStripeService.return_value
        mock_service.process_webhook.side_effect = RuntimeError('Processing failed')

        response = self.client.post(
            self.url,
            data=b'{"type": "customer.subscription.updated"}',
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='sig_test',
        )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_webhook_accepts_post_only(self):
        """Webhook endpoint should only accept POST requests."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
