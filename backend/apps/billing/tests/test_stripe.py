"""
Detex — Billing Stripe Service Tests.

Tests for StripeService with mocked stripe module.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription


@override_settings(STRIPE_SECRET_KEY='sk_test_fake', STRIPE_WEBHOOK_SECRET='whsec_fake')
class StripeServiceTests(TestCase):
    """Tests for the StripeService class."""

    def setUp(self):
        """Create test user, plan, and subscription."""
        self.user = User.objects.create_user(
            email='stripe@example.com',
            password='Pass1234!',
        )
        self.plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            price_monthly=19.99,
            stripe_price_id_monthly='price_monthly_123',
            stripe_price_id_yearly='price_yearly_456',
        )
        self.subscription = Subscription.objects.create(
            user=self.user,
            plan=self.plan,
            status='active',
        )

    @patch('apps.billing.services.stripe_service.stripe')
    def test_create_customer(self, mock_stripe):
        """create_customer should call stripe.Customer.create."""
        from apps.billing.services.stripe_service import StripeService

        mock_stripe.Customer.create.return_value = MagicMock(id='cus_test123')

        service = StripeService()
        customer_id = service.create_customer(self.user)

        self.assertEqual(customer_id, 'cus_test123')
        mock_stripe.Customer.create.assert_called_once()

    @patch('apps.billing.services.stripe_service.stripe')
    def test_create_subscription(self, mock_stripe):
        """create_subscription should create a Stripe subscription."""
        from apps.billing.services.stripe_service import StripeService

        mock_stripe.Customer.create.return_value = MagicMock(id='cus_test456')

        mock_sub = MagicMock()
        mock_sub.id = 'sub_test789'
        mock_sub.status = 'incomplete'
        mock_sub.latest_invoice.payment_intent.client_secret = 'pi_secret_abc'
        mock_stripe.Subscription.create.return_value = mock_sub

        service = StripeService()
        result = service.create_subscription(
            user=self.user,
            plan=self.plan,
            billing_period='monthly',
        )

        self.assertEqual(result['subscription_id'], 'sub_test789')
        self.assertEqual(result['client_secret'], 'pi_secret_abc')

    @patch('apps.billing.services.stripe_service.stripe')
    def test_cancel_subscription(self, mock_stripe):
        """cancel_subscription should call stripe.Subscription.modify."""
        from apps.billing.services.stripe_service import StripeService

        service = StripeService()
        service.cancel_subscription('sub_test_cancel')

        mock_stripe.Subscription.modify.assert_called_once_with(
            'sub_test_cancel',
            cancel_at_period_end=True,
        )

    @patch('apps.billing.services.stripe_service.stripe')
    def test_upgrade_subscription(self, mock_stripe):
        """upgrade_subscription should modify the subscription with new price."""
        from apps.billing.services.stripe_service import StripeService

        mock_sub = MagicMock()
        mock_sub.__getitem__ = MagicMock(return_value=MagicMock(
            data=[MagicMock(id='si_item_123')]
        ))
        mock_stripe.Subscription.retrieve.return_value = mock_sub

        mock_updated = MagicMock()
        mock_updated.id = 'sub_upgraded'
        mock_updated.status = 'active'
        mock_stripe.Subscription.modify.return_value = mock_updated

        service = StripeService()
        result = service.upgrade_subscription('sub_old', 'price_new')

        self.assertEqual(result['subscription_id'], 'sub_upgraded')

    @patch('apps.billing.services.stripe_service.stripe')
    def test_process_webhook_invalid_signature(self, mock_stripe):
        """Invalid webhook signature should raise ValueError."""
        from apps.billing.services.stripe_service import StripeService

        mock_stripe.Webhook.construct_event.side_effect = (
            mock_stripe.error.SignatureVerificationError
        )

        service = StripeService()
        with self.assertRaises(ValueError):
            service.process_webhook(b'payload', 'bad_sig')
