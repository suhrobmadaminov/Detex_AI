"""
Detex — Plagiarism View Tests.

Tests for PlagiarismCheckView and FactCheckView with auth.
"""

from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription


class PlagiarismCheckViewTests(TestCase):
    """Tests for the PlagiarismCheckView endpoint."""

    def setUp(self):
        """Create test users with and without plagiarism access."""
        self.client = APIClient()
        self.url = '/api/v1/plagiarism/check/'

        self.pro_user = User.objects.create_user(
            email='pro_plag@example.com',
            password='Pass1234!',
        )
        self.pro_plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            has_plagiarism=True,
            plagiarism_checks_per_month=50,
        )
        Subscription.objects.create(
            user=self.pro_user,
            plan=self.pro_plan,
            status='active',
        )

        self.free_user = User.objects.create_user(
            email='free_plag@example.com',
            password='Pass1234!',
        )
        self.free_plan = Plan.objects.create(
            name='free',
            display_name='Free',
            has_plagiarism=False,
        )
        Subscription.objects.create(
            user=self.free_user,
            plan=self.free_plan,
            status='active',
        )

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.post(
            self.url,
            {'text': 'Check this text for plagiarism.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_free_user_denied(self):
        """User without plagiarism access should be denied."""
        self.client.force_authenticate(user=self.free_user)
        response = self.client.post(
            self.url,
            {'text': 'Check this text for plagiarism.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch('apps.plagiarism.views.run_plagiarism_check.delay')
    @patch('apps.billing.services.usage_tracker.UsageTracker.increment')
    @patch('apps.billing.services.usage_tracker.UsageTracker.check_limit', return_value=True)
    def test_pro_user_can_check(self, mock_limit, mock_incr, mock_task):
        """User with plagiarism access should be able to submit check."""
        mock_task.return_value.id = 'fake-task-id'
        self.client.force_authenticate(user=self.pro_user)
        response = self.client.post(
            self.url,
            {'text': 'This is a text to check for plagiarism matches.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class FactCheckViewTests(TestCase):
    """Tests for the FactCheckView endpoint."""

    def setUp(self):
        """Create test users."""
        self.client = APIClient()
        self.url = '/api/v1/plagiarism/factcheck/check/'

        self.pro_user = User.objects.create_user(
            email='pro_fact@example.com',
            password='Pass1234!',
        )
        self.plan = Plan.objects.create(
            name='team',
            display_name='Team',
            has_plagiarism=True,
            has_fact_check=True,
            fact_checks_per_month=20,
        )
        Subscription.objects.create(
            user=self.pro_user,
            plan=self.plan,
            status='active',
        )

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.post(
            self.url,
            {'text': 'The Earth is round.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.plagiarism.views.run_fact_check.delay')
    @patch('apps.billing.services.usage_tracker.UsageTracker.increment')
    @patch('apps.billing.services.usage_tracker.UsageTracker.check_limit', return_value=True)
    def test_authorized_user_can_fact_check(self, mock_limit, mock_incr, mock_task):
        """Authorized user should be able to submit fact check."""
        mock_task.return_value.id = 'fake-task-id'
        self.client.force_authenticate(user=self.pro_user)
        response = self.client.post(
            self.url,
            {'text': 'The speed of light is approximately 299,792,458 meters per second.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
