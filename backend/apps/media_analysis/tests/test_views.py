"""
Detex — Media Analysis View Tests.

Tests for upload endpoints with auth and HasMediaAccess permission.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Plan, Subscription


class MediaUploadViewTests(TestCase):
    """Tests for media upload endpoints."""

    def setUp(self):
        """Create test users with and without media access."""
        self.client = APIClient()

        # User with media access
        self.pro_user = User.objects.create_user(
            email='pro_media@example.com',
            password='Pass1234!',
        )
        self.pro_plan = Plan.objects.create(
            name='pro',
            display_name='Pro',
            has_media_analysis=True,
            media_files_per_month=20,
        )
        Subscription.objects.create(
            user=self.pro_user,
            plan=self.pro_plan,
            status='active',
        )

        # User without media access
        self.free_user = User.objects.create_user(
            email='free_media@example.com',
            password='Pass1234!',
        )
        self.free_plan = Plan.objects.create(
            name='free',
            display_name='Free',
            has_media_analysis=False,
        )
        Subscription.objects.create(
            user=self.free_user,
            plan=self.free_plan,
            status='active',
        )

    def test_video_upload_requires_auth(self):
        """Video upload endpoint should require authentication."""
        fake_file = SimpleUploadedFile('test.mp4', b'video', content_type='video/mp4')
        response = self.client.post('/api/v1/media/video/', {'file': fake_file})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_audio_upload_requires_auth(self):
        """Audio upload endpoint should require authentication."""
        fake_file = SimpleUploadedFile('test.wav', b'audio', content_type='audio/wav')
        response = self.client.post('/api/v1/media/audio/', {'file': fake_file})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_image_upload_requires_auth(self):
        """Image upload endpoint should require authentication."""
        fake_file = SimpleUploadedFile('test.jpg', b'image', content_type='image/jpeg')
        response = self.client.post('/api/v1/media/image/', {'file': fake_file})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_free_user_denied_video_upload(self):
        """User without media access should be denied."""
        self.client.force_authenticate(user=self.free_user)
        fake_file = SimpleUploadedFile('test.mp4', b'video', content_type='video/mp4')
        response = self.client.post('/api/v1/media/video/', {'file': fake_file})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_free_user_denied_image_upload(self):
        """User without media access should be denied image upload."""
        self.client.force_authenticate(user=self.free_user)
        fake_file = SimpleUploadedFile('test.jpg', b'image', content_type='image/jpeg')
        response = self.client.post('/api/v1/media/image/', {'file': fake_file})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_media_scan_list_requires_auth(self):
        """Media scan list should require authentication."""
        response = self.client.get('/api/v1/media/scans/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_media_scan_list_returns_200(self):
        """Authenticated user should get 200 from scan list."""
        self.client.force_authenticate(user=self.pro_user)
        response = self.client.get('/api/v1/media/scans/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
