"""
Detex — Billing Usage Tracker Tests.

Tests for UsageTracker.check_limit, increment, and get_usage with mocked Redis.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription
from apps.billing.services.usage_tracker import UsageTracker


class UsageTrackerCheckLimitTests(TestCase):
    """Tests for UsageTracker.check_limit()."""

    def setUp(self):
        """Create test user with subscription."""
        self.user = User.objects.create_user(
            email='usage@example.com',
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

    @patch.object(UsageTracker, '_get_redis')
    def test_check_limit_within_limit(self, mock_redis_getter):
        """User within daily scan limit should be allowed."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 3  # 3 out of 5
        mock_redis_getter.return_value = mock_redis

        result = UsageTracker.check_limit(self.user, 'scan')
        self.assertTrue(result)

    @patch.object(UsageTracker, '_get_redis')
    def test_check_limit_exceeded(self, mock_redis_getter):
        """User exceeding daily scan limit should be blocked."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 5  # 5 out of 5
        mock_redis_getter.return_value = mock_redis

        result = UsageTracker.check_limit(self.user, 'scan')
        self.assertFalse(result)

    @patch.object(UsageTracker, '_get_redis')
    def test_check_limit_unlimited(self, mock_redis_getter):
        """Plans with -1 limit should always allow."""
        self.plan.scans_per_day = -1
        self.plan.save()

        mock_redis = MagicMock()
        mock_redis.get.return_value = 999
        mock_redis_getter.return_value = mock_redis

        result = UsageTracker.check_limit(self.user, 'scan')
        self.assertTrue(result)

    def test_superadmin_always_allowed(self):
        """Superadmin should always pass limit check."""
        admin = User.objects.create_user(
            email='admin@example.com',
            password='Pass1234!',
            is_superadmin=True,
        )
        result = UsageTracker.check_limit(admin, 'scan')
        self.assertTrue(result)

    @patch.object(UsageTracker, '_get_redis')
    def test_check_words_limit(self, mock_redis_getter):
        """Monthly words limit should be enforced."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 9000  # 9000 out of 10000
        mock_redis_getter.return_value = mock_redis

        result = UsageTracker.check_limit(self.user, 'words')
        self.assertTrue(result)

    @patch.object(UsageTracker, '_get_redis')
    def test_check_words_limit_exceeded(self, mock_redis_getter):
        """Exceeding monthly words limit should be blocked."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 10000  # 10000 out of 10000
        mock_redis_getter.return_value = mock_redis

        result = UsageTracker.check_limit(self.user, 'words')
        self.assertFalse(result)


class UsageTrackerIncrementTests(TestCase):
    """Tests for UsageTracker.increment()."""

    def setUp(self):
        """Create test user."""
        self.user = User.objects.create_user(
            email='incr@example.com',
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

    @patch.object(UsageTracker, '_get_redis')
    def test_increment_sets_value_on_first_call(self, mock_redis_getter):
        """First increment should set the value with TTL."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = None
        mock_redis_getter.return_value = mock_redis

        UsageTracker.increment(self.user, 'scan')

        mock_redis.set.assert_called()

    @patch.object(UsageTracker, '_get_redis')
    def test_increment_increments_existing(self, mock_redis_getter):
        """Subsequent increment should use incr."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 3
        mock_redis_getter.return_value = mock_redis

        UsageTracker.increment(self.user, 'scan')

        mock_redis.incr.assert_called()

    @patch.object(UsageTracker, '_get_redis')
    def test_increment_with_amount(self, mock_redis_getter):
        """Increment with custom amount should pass amount to Redis."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = None
        mock_redis_getter.return_value = mock_redis

        UsageTracker.increment(self.user, 'words', amount=500)

        # Should set with the word count amount
        call_args = mock_redis.set.call_args_list
        self.assertTrue(any(500 in call.args for call in call_args))


class UsageTrackerGetUsageTests(TestCase):
    """Tests for UsageTracker.get_usage()."""

    def setUp(self):
        """Create test user with subscription."""
        self.user = User.objects.create_user(
            email='getusage@example.com',
            password='Pass1234!',
        )
        self.plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            scans_per_day=100,
            words_per_month=500000,
            humanize_words_per_month=50000,
            media_files_per_month=20,
            api_requests_per_day=1000,
        )
        Subscription.objects.create(
            user=self.user,
            plan=self.plan,
            status='active',
        )

    @patch.object(UsageTracker, '_get_redis')
    def test_get_usage_returns_all_keys(self, mock_redis_getter):
        """get_usage should return all expected usage counters."""
        mock_redis = MagicMock()
        mock_redis.get.return_value = 0
        mock_redis_getter.return_value = mock_redis

        usage = UsageTracker.get_usage(self.user)

        self.assertIn('scans_today', usage)
        self.assertIn('scans_limit_daily', usage)
        self.assertIn('words_this_month', usage)
        self.assertIn('words_limit_monthly', usage)
        self.assertIn('humanize_words_this_month', usage)
        self.assertIn('plan_name', usage)
        self.assertEqual(usage['plan_name'], 'Pro')

    def test_get_usage_no_subscription(self):
        """User without subscription should get error."""
        no_sub_user = User.objects.create_user(
            email='nosub@example.com',
            password='Pass1234!',
        )
        usage = UsageTracker.get_usage(no_sub_user)
        self.assertIn('error', usage)
