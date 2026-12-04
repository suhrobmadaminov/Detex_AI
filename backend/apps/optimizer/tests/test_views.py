"""
Detex — Optimizer View Tests.

Tests for ReadabilityView, GrammarCheckView, and SEOAnalyzeView.
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.optimizer.services.readability import ReadabilityScores


class ReadabilityViewTests(TestCase):
    """Tests for the ReadabilityView endpoint."""

    def setUp(self):
        """Create test user and client."""
        self.client = APIClient()
        self.url = '/api/v1/optimizer/readability/'
        self.user = User.objects.create_user(
            email='readability@example.com',
            password='Pass1234!',
        )

    def test_requires_auth(self):
        """Readability endpoint should require authentication."""
        response = self.client.post(
            self.url,
            {'text': 'Some text to analyze.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.optimizer.views.ReadabilityAnalyzer')
    def test_successful_analysis(self, MockAnalyzer):
        """Authenticated POST with valid text should return readability scores."""
        mock_analyzer = MockAnalyzer.return_value
        mock_analyzer.analyze.return_value = ReadabilityScores(
            flesch_kincaid=8.5,
            flesch_reading_ease=65.0,
            gunning_fog=10.2,
            coleman_liau=9.1,
            smog=9.8,
            ari=8.9,
            grade_level='9th Grade (High School)',
            recommendations=['Text readability is good.'],
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'text': 'This is a test text for readability analysis with sufficient length.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('flesch_kincaid', response.data)
        self.assertIn('grade_level', response.data)


class GrammarCheckViewTests(TestCase):
    """Tests for the GrammarCheckView endpoint."""

    def setUp(self):
        """Create test user and client."""
        self.client = APIClient()
        self.url = '/api/v1/optimizer/grammar/'
        self.user = User.objects.create_user(
            email='grammar@example.com',
            password='Pass1234!',
        )

    def test_requires_auth(self):
        """Grammar check endpoint should require authentication."""
        response = self.client.post(
            self.url,
            {'text': 'Some text.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.optimizer.views.GrammarChecker')
    def test_successful_check(self, MockChecker):
        """Authenticated POST should return grammar check results."""
        mock_result = MagicMock()
        mock_result.total_errors = 0
        mock_result.errors = []
        mock_result.corrected_text = 'This is correct text.'
        MockChecker.return_value.check.return_value = mock_result

        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'text': 'This is correct text.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class SEOAnalyzeViewTests(TestCase):
    """Tests for the SEOAnalyzeView endpoint."""

    def setUp(self):
        """Create test user and client."""
        self.client = APIClient()
        self.url = '/api/v1/optimizer/seo/'
        self.user = User.objects.create_user(
            email='seo@example.com',
            password='Pass1234!',
        )

    def test_requires_auth(self):
        """SEO analysis endpoint should require authentication."""
        response = self.client.post(
            self.url,
            {'text': 'Some text.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.optimizer.views.SEOOptimizer')
    def test_successful_analysis(self, MockOptimizer):
        """Authenticated POST should return SEO analysis results."""
        mock_result = MagicMock()
        mock_result.keyword_density = {'ai': {'count': 5, 'density': 2.5}}
        mock_result.heading_structure = {'h1': 1, 'h2': 3}
        mock_result.meta_description_suggestion = 'A great article about AI.'
        mock_result.content_length_analysis = {'word_count': 500, 'status': 'good'}
        mock_result.score = 75.0
        mock_result.recommendations = ['Add more H2 headings.']
        MockOptimizer.return_value.analyze.return_value = mock_result

        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {'text': 'This is a text about AI detection and optimization.'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
