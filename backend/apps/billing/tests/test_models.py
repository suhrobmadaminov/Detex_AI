"""
Detex — Billing Model Tests.

Tests for Plan, Subscription, Payment, Invoice, and PromoCode.
"""

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.models import Invoice, Payment, Plan, PromoCode, Subscription


class PlanModelTests(TestCase):
    """Tests for the Plan model."""

    def test_create_plan(self):
        """A Plan should be created with all features and limits."""
        plan = Plan.objects.create(
            name='pro',
            display_name='Pro Plan',
            price_monthly=19.99,
            price_yearly=199.99,
            scans_per_day=-1,
            words_per_month=100000,
            has_humanizer=True,
            has_media_analysis=True,
        )
        self.assertEqual(plan.display_name, 'Pro Plan')
        self.assertEqual(plan.scans_per_day, -1)
        self.assertTrue(plan.has_humanizer)
        self.assertTrue(plan.is_active)

    def test_plan_str(self):
        """String representation should return display_name."""
        plan = Plan.objects.create(name='free', display_name='Free Plan')
        self.assertEqual(str(plan), 'Free Plan')


class SubscriptionModelTests(TestCase):
    """Tests for the Subscription model."""

    def setUp(self):
        """Create a test user and plan."""
        self.user = User.objects.create_user(
            email='sub@example.com',
            password='Pass1234!',
        )
        self.plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            price_monthly=19.99,
        )

    def test_create_subscription(self):
        """A Subscription should link a user to a plan."""
        sub = Subscription.objects.create(
            user=self.user,
            plan=self.plan,
            status='active',
            billing_period='monthly',
        )
        self.assertEqual(sub.user, self.user)
        self.assertEqual(sub.plan, self.plan)
        self.assertEqual(sub.status, 'active')

    def test_subscription_str(self):
        """String representation should include user, plan, and status."""
        sub = Subscription.objects.create(
            user=self.user,
            plan=self.plan,
            status='active',
        )
        self.assertIn('Pro', str(sub))
        self.assertIn('active', str(sub))


class PaymentModelTests(TestCase):
    """Tests for the Payment model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='pay@example.com',
            password='Pass1234!',
        )

    def test_create_payment(self):
        """A Payment record should be created with correct fields."""
        payment = Payment.objects.create(
            user=self.user,
            amount=19.99,
            currency='USD',
            payment_method='stripe',
            status='completed',
        )
        self.assertEqual(payment.amount, 19.99)
        self.assertEqual(payment.status, 'completed')
        self.assertEqual(payment.currency, 'USD')

    def test_payment_str(self):
        """String representation should include amount and status."""
        payment = Payment.objects.create(
            user=self.user,
            amount=29.99,
            status='pending',
        )
        self.assertIn('29.99', str(payment))


class InvoiceModelTests(TestCase):
    """Tests for the Invoice model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='invoice@example.com',
            password='Pass1234!',
        )

    def test_create_invoice(self):
        """An Invoice should be created with correct defaults."""
        invoice = Invoice.objects.create(
            user=self.user,
            amount=19.99,
            status='draft',
        )
        self.assertEqual(invoice.status, 'draft')
        self.assertEqual(invoice.currency, 'USD')
        self.assertIsNotNone(invoice.id)


class PromoCodeModelTests(TestCase):
    """Tests for the PromoCode model."""

    def test_create_promo_code(self):
        """A PromoCode should be created with correct attributes."""
        now = timezone.now()
        promo = PromoCode.objects.create(
            code='SAVE20',
            discount_percent=20,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=30),
            max_uses=100,
        )
        self.assertEqual(promo.code, 'SAVE20')
        self.assertEqual(promo.discount_percent, 20)
        self.assertTrue(promo.is_active)

    def test_promo_is_valid_within_dates(self):
        """Promo code within valid date range should be valid."""
        now = timezone.now()
        promo = PromoCode.objects.create(
            code='VALID',
            discount_percent=10,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=30),
            max_uses=0,
        )
        self.assertTrue(promo.is_valid)

    def test_promo_expired_is_invalid(self):
        """Expired promo code should be invalid."""
        now = timezone.now()
        promo = PromoCode.objects.create(
            code='EXPIRED',
            discount_percent=10,
            valid_from=now - timedelta(days=30),
            valid_until=now - timedelta(days=1),
        )
        self.assertFalse(promo.is_valid)

    def test_promo_max_uses_reached_is_invalid(self):
        """Promo with max uses reached should be invalid."""
        now = timezone.now()
        promo = PromoCode.objects.create(
            code='MAXED',
            discount_percent=10,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=30),
            max_uses=5,
            current_uses=5,
        )
        self.assertFalse(promo.is_valid)

    def test_promo_inactive_is_invalid(self):
        """Deactivated promo code should be invalid."""
        now = timezone.now()
        promo = PromoCode.objects.create(
            code='INACTIVE',
            discount_percent=10,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=30),
            is_active=False,
        )
        self.assertFalse(promo.is_valid)
