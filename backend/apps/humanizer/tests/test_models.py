"""
Detex — Humanizer Model Tests.

Tests for HumanizeRequest and HumanizeResult creation and relationships.
"""

from django.test import TestCase

from apps.accounts.models import User
from apps.humanizer.models import HumanizeRequest, HumanizeResult


class HumanizeRequestModelTests(TestCase):
    """Tests for the HumanizeRequest model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='humanizer@example.com',
            password='Pass1234!',
        )

    def test_create_humanize_request(self):
        """A HumanizeRequest should be created with default values."""
        req = HumanizeRequest.objects.create(
            user=self.user,
            original_text='This is AI-generated text that needs humanization.',
            word_count=8,
        )
        self.assertEqual(req.status, 'pending')
        self.assertEqual(req.user, self.user)
        self.assertEqual(req.readability, 'university')
        self.assertEqual(req.purpose, 'general')
        self.assertEqual(req.intensity, 'balanced')
        self.assertIsNotNone(req.id)
        self.assertIsNotNone(req.created_at)

    def test_request_str(self):
        """String representation should include id and status."""
        req = HumanizeRequest.objects.create(
            user=self.user,
            original_text='Test text.',
        )
        self.assertIn('pending', str(req))

    def test_status_transitions(self):
        """Status should be updatable through the pipeline stages."""
        req = HumanizeRequest.objects.create(
            user=self.user,
            original_text='Test text.',
            status='pending',
        )
        req.status = 'processing'
        req.save(update_fields=['status'])
        req.refresh_from_db()
        self.assertEqual(req.status, 'processing')

        req.status = 'completed'
        req.save(update_fields=['status'])
        req.refresh_from_db()
        self.assertEqual(req.status, 'completed')


class HumanizeResultModelTests(TestCase):
    """Tests for the HumanizeResult model."""

    def setUp(self):
        """Create a test user and request."""
        self.user = User.objects.create_user(
            email='result@example.com',
            password='Pass1234!',
        )
        self.request_obj = HumanizeRequest.objects.create(
            user=self.user,
            original_text='AI generated text for testing.',
            status='completed',
        )

    def test_create_humanize_result(self):
        """A HumanizeResult should be created and linked to a request."""
        result = HumanizeResult.objects.create(
            request=self.request_obj,
            humanized_text='The humanized version of the text.',
            meaning_preservation=0.92,
            ai_score_before=85.0,
            ai_score_after=12.0,
            grammar_score=0.95,
            fluency_score=0.90,
            iterations_count=2,
            original_word_count=5,
            humanized_word_count=6,
        )
        self.assertEqual(result.request, self.request_obj)
        self.assertEqual(result.meaning_preservation, 0.92)
        self.assertEqual(result.ai_score_before, 85.0)
        self.assertEqual(result.ai_score_after, 12.0)

    def test_result_relationship(self):
        """Request should be accessible via its related result."""
        HumanizeResult.objects.create(
            request=self.request_obj,
            humanized_text='Humanized text.',
            ai_score_before=80.0,
            ai_score_after=15.0,
        )
        self.assertEqual(self.request_obj.result.ai_score_before, 80.0)

    def test_result_str(self):
        """String representation should show score transition."""
        result = HumanizeResult.objects.create(
            request=self.request_obj,
            humanized_text='Text.',
            ai_score_before=80.0,
            ai_score_after=15.0,
        )
        result_str = str(result)
        self.assertIn('80.0', result_str)
        self.assertIn('15.0', result_str)
