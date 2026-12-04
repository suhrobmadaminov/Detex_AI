"""
Detex — Detection Serializer Tests.

Tests for ScanTextCreateSerializer validation and ScanListSerializer output.
"""

from django.test import TestCase

from apps.accounts.models import User
from apps.detection.models import Scan
from apps.detection.serializers import ScanListSerializer, ScanTextCreateSerializer


class ScanTextCreateSerializerTests(TestCase):
    """Tests for the ScanTextCreateSerializer."""

    def test_valid_text(self):
        """Text meeting minimum length should pass validation."""
        data = {'text': 'This is a valid test text for scanning purposes.'}
        serializer = ScanTextCreateSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_text_too_short(self):
        """Text shorter than min_length (10) should fail."""
        data = {'text': 'Short'}
        serializer = ScanTextCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('text', serializer.errors)

    def test_text_at_minimum_length(self):
        """Text exactly at min_length boundary should pass."""
        data = {'text': 'A' * 10}
        serializer = ScanTextCreateSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_empty_text_rejected(self):
        """Empty text should be rejected."""
        data = {'text': ''}
        serializer = ScanTextCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('text', serializer.errors)

    def test_language_defaults_to_auto(self):
        """Language should default to 'auto' when not provided."""
        data = {'text': 'This is a test text for detection.'}
        serializer = ScanTextCreateSerializer(data=data)
        serializer.is_valid()
        self.assertEqual(serializer.validated_data['language'], 'auto')

    def test_custom_language_accepted(self):
        """A custom language value should be accepted."""
        data = {'text': 'This is a test text for detection.', 'language': 'en'}
        serializer = ScanTextCreateSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['language'], 'en')


class ScanListSerializerTests(TestCase):
    """Tests for the ScanListSerializer."""

    def setUp(self):
        """Create a test user and scan."""
        self.user = User.objects.create_user(
            email='listtest@example.com',
            password='Pass1234!',
        )
        self.scan = Scan.objects.create(
            user=self.user,
            text='Test text for listing.',
            scan_type='text',
            status='completed',
            word_count=4,
            language_detected='en',
            processing_time_ms=150,
        )

    def test_output_fields(self):
        """Serialized output should contain all expected compact fields."""
        serializer = ScanListSerializer(self.scan)
        data = serializer.data
        self.assertIn('id', data)
        self.assertEqual(data['scan_type'], 'text')
        self.assertEqual(data['status'], 'completed')
        self.assertEqual(data['word_count'], 4)
        self.assertEqual(data['language_detected'], 'en')
        self.assertEqual(data['processing_time_ms'], 150)
        self.assertIn('created_at', data)

    def test_text_not_in_list_output(self):
        """Full text should not be included in list serializer output."""
        serializer = ScanListSerializer(self.scan)
        self.assertNotIn('text', serializer.data)
