"""
Detex — Detection View Tests.

Tests for ScanTextView, ScanListView, and ScanDetailView.
"""

from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.detection.models import Scan


class ScanTextViewTests(TestCase):
    """Tests for the ScanTextView endpoint."""

    def setUp(self):
        """Create a test user and API client."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='scantext@example.com',
            password='Pass1234!',
            is_email_verified=True,
        )
        self.url = '/api/v1/detection/text/'

    @patch('apps.detection.views.run_detection_pipeline.delay')
    @patch('apps.billing.services.usage_tracker.UsageTracker.increment')
    @patch('apps.billing.services.usage_tracker.UsageTracker.check_limit', return_value=True)
    def test_post_with_auth_creates_scan(self, mock_limit, mock_incr, mock_task):
        """Authenticated POST with valid text should create a scan."""
        mock_task.return_value.id = 'fake-task-id'
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'text': 'This is a test text that should be long enough for scanning.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Scan.objects.count(), 1)
        scan = Scan.objects.first()
        self.assertEqual(scan.user, self.user)
        self.assertEqual(scan.scan_type, 'text')

    def test_post_without_auth_returns_401(self):
        """Unauthenticated POST should return 401."""
        response = self.client.post(
            self.url,
            {'text': 'Some text for scanning.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.billing.services.usage_tracker.UsageTracker.check_limit', return_value=True)
    def test_post_with_short_text_returns_400(self, mock_limit):
        """POST with text too short should return 400."""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'text': 'Short'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ScanListViewTests(TestCase):
    """Tests for the ScanListView endpoint."""

    def setUp(self):
        """Create test users and scans."""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            email='user1@example.com',
            password='Pass1234!',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='Pass1234!',
        )
        self.scan1 = Scan.objects.create(
            user=self.user1,
            text='User 1 scan text.',
            scan_type='text',
        )
        self.scan2 = Scan.objects.create(
            user=self.user2,
            text='User 2 scan text.',
            scan_type='text',
        )
        self.url = '/api/v1/detection/scans/'

    def test_user_sees_only_own_scans(self):
        """Authenticated user should only see their own scans."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        scan_ids = [s['id'] for s in response.data.get('results', response.data)]
        self.assertIn(str(self.scan1.id), scan_ids)
        self.assertNotIn(str(self.scan2.id), scan_ids)

    def test_unauthenticated_returns_401(self):
        """Unauthenticated request should return 401."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ScanDetailViewTests(TestCase):
    """Tests for the ScanDetailView endpoint."""

    def setUp(self):
        """Create test users and a scan."""
        self.client = APIClient()
        self.owner = User.objects.create_user(
            email='owner@example.com',
            password='Pass1234!',
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.owner,
            text='Owner scan text content.',
            scan_type='text',
            status='completed',
        )

    def test_owner_can_view_own_scan(self):
        """Owner should be able to view their own scan details."""
        self.client.force_authenticate(user=self.owner)
        url = f'/api/v1/detection/scans/{self.scan.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], str(self.scan.id))

    def test_other_user_denied_access(self):
        """Non-owner should receive 403."""
        self.client.force_authenticate(user=self.other)
        url = f'/api/v1/detection/scans/{self.scan.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_superadmin_can_view_any_scan(self):
        """Superadmin should be able to view any scan."""
        admin = User.objects.create_user(
            email='admin@example.com',
            password='Pass1234!',
            is_superadmin=True,
        )
        self.client.force_authenticate(user=admin)
        url = f'/api/v1/detection/scans/{self.scan.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
