"""
Detex — Billing View Tests.

Tests for PlansListView, SubscribeView, and UsageView.
"""

from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription


class PlansListViewTests(TestCase):
    """Tests for the PlansListView endpoint."""

    def setUp(self):
        """Create test plans and client."""
        self.client = APIClient()
        self.url = '/api/v1/billing/plans/'
        Plan.objects.create(
            name='free',
            display_name='Free',
            is_active=True,
            sort_order=0,
        )
        Plan.objects.create(
            name='pro',
            display_name='Pro',
            price_monthly=19.99,
            is_active=True,
            sort_order=1,
        )

    def test_plans_list_is_public(self):
        """Plans list should be accessible without authentication."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 2)

    def test_plans_contain_expected_fields(self):
        """Each plan should have name and display_name fields."""
        response = self.client.get(self.url)
        plan_data = response.data[0]
        self.assertIn('name', plan_data)
        self.assertIn('display_name', plan_data)


class SubscribeViewTests(TestCase):
    """Tests for the SubscribeView endpoint."""

    def setUp(self):
        """Create test user, plans, and client."""
        self.client = APIClient()
        self.url = '/api/v1/billing/subscribe/'
        self.user = User.objects.create_user(
            email='subscribe@example.com',
            password='Pass1234!',
        )
        self.free_plan = Plan.objects.create(
            name='free',
            display_name='Free',
        )
        self.pro_plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            price_monthly=19.99,
            stripe_price_id_monthly='price_pro_monthly',
        )
        Subscription.objects.create(
            user=self.user,
            plan=self.free_plan,
            status='active',
        )

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.post(
            self.url,
            {'plan_id': str(self.pro_plan.id), 'billing_period': 'monthly'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscribe_to_free_rejected(self):
        """Subscribing to the free plan should be rejected."""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'plan_id': str(self.free_plan.id), 'billing_period': 'monthly'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UsageViewTests(TestCase):
    """Tests for the UsageView endpoint."""

    def setUp(self):
        """Create test user with subscription."""
        self.client = APIClient()
        self.url = '/api/v1/billing/usage/'
        self.user = User.objects.create_user(
            email='usageview@example.com',
            password='Pass1234!',
        )
        self.plan = Plan.objects.create(
            name='free',
            display_name='Free',
            scans_per_day=5,
            words_per_month=10000,
        )
        Subscription.objects.create(
            user=self.user,
            plan=self.plan,
            status='active',
        )

    @patch('apps.billing.services.usage_tracker.UsageTracker._get_redis')
    def test_usage_requires_auth(self, mock_redis):
        """Usage endpoint should require authentication."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.billing.services.usage_tracker.UsageTracker._get_redis')
    def test_usage_returns_data(self, mock_redis_getter):
        """Authenticated request should return usage data."""
        mock_redis = patch('apps.billing.services.usage_tracker.caches', {}).start()
        mock_redis_getter.return_value = None

        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('scans_today', response.data)
        self.assertIn('plan_name', response.data)
