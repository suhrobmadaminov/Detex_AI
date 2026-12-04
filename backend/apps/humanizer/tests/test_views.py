"""
Detex — Humanizer View Tests.

Tests for HumanizeTextView and HumanizeHistoryView.
"""

from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription
from apps.humanizer.models import HumanizeRequest


class HumanizeTextViewTests(TestCase):
    """Tests for the HumanizeTextView endpoint."""

    def setUp(self):
        """Create test users with appropriate subscriptions."""
        self.client = APIClient()
        self.url = '/api/v1/humanizer/text/'

        # User with humanizer access
        self.pro_user = User.objects.create_user(
            email='pro@example.com',
            password='Pass1234!',
        )
        self.pro_plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            has_humanizer=True,
            humanize_words_per_month=50000,
        )
        Subscription.objects.create(
            user=self.pro_user,
            plan=self.pro_plan,
            status='active',
        )

        # User without humanizer access
        self.free_user = User.objects.create_user(
            email='free@example.com',
            password='Pass1234!',
        )
        self.free_plan = Plan.objects.create(
            name='free',
            display_name='Free',
            has_humanizer=False,
        )
        Subscription.objects.create(
            user=self.free_user,
            plan=self.free_plan,
            status='active',
        )

    @patch('apps.humanizer.views.run_humanize_pipeline.delay')
    @patch('apps.billing.services.usage_tracker.UsageTracker.increment')
    @patch('apps.billing.services.usage_tracker.UsageTracker.check_limit', return_value=True)
    def test_pro_user_can_humanize(self, mock_limit, mock_incr, mock_task):
        """User with humanizer access should be able to submit text."""
        mock_task.return_value.id = 'fake-task-id'
        self.client.force_authenticate(user=self.pro_user)
        response = self.client.post(
            self.url,
            {
                'text': 'This AI-generated text needs to be humanized for natural reading.',
                'readability': 'university',
                'purpose': 'general',
                'intensity': 'balanced',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('id', response.data)

    def test_free_user_denied(self):
        """User without humanizer access should be denied."""
        self.client.force_authenticate(user=self.free_user)
        response = self.client.post(
            self.url,
            {'text': 'Some text to humanize.', 'readability': 'university',
             'purpose': 'general', 'intensity': 'balanced'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.post(
            self.url,
            {'text': 'Some text.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class HumanizeHistoryViewTests(TestCase):
    """Tests for the HumanizeHistoryView endpoint."""

    def setUp(self):
        """Create test users and requests."""
        self.client = APIClient()
        self.url = '/api/v1/humanizer/requests/'
        self.user1 = User.objects.create_user(
            email='hist1@example.com',
            password='Pass1234!',
        )
        self.user2 = User.objects.create_user(
            email='hist2@example.com',
            password='Pass1234!',
        )
        HumanizeRequest.objects.create(
            user=self.user1,
            original_text='User 1 text.',
            status='completed',
        )
        HumanizeRequest.objects.create(
            user=self.user2,
            original_text='User 2 text.',
            status='completed',
        )

    def test_user_sees_only_own_history(self):
        """Users should only see their own humanization history."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get('results', response.data)
        self.assertEqual(len(results), 1)

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
