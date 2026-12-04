"""
Detex — Plagiarism Task Tests.

Tests for run_plagiarism_check and run_fact_check with mocked services.
"""

from unittest.mock import patch

from django.test import TestCase

from apps.accounts.models import User
from apps.plagiarism.models import (
    FactCheckResult,
    FactCheckScan,
    FactClaim,
    PlagiarismMatch,
    PlagiarismScan,
)


class RunPlagiarismCheckTests(TestCase):
    """Tests for the run_plagiarism_check Celery task."""

    def setUp(self):
        """Create a test user and plagiarism scan."""
        self.user = User.objects.create_user(
            email='plag_task@example.com',
            password='Pass1234!',
        )
        self.scan = PlagiarismScan.objects.create(
            user=self.user,
            text='This is text that might be plagiarized from various sources online.',
            word_count=12,
            status='pending',
        )

    @patch('apps.plagiarism.tasks.PlagiarismChecker')
    def test_successful_check_creates_matches(self, MockChecker):
        """Successful check should create PlagiarismMatch records."""
        from apps.plagiarism.tasks import run_plagiarism_check

        mock_checker = MockChecker.return_value
        mock_checker.check.return_value = {
            'matches': [
                {
                    'matched_text': 'plagiarized from various',
                    'source_url': 'https://example.com/source',
                    'source_title': 'Source Page',
                    'similarity_score': 0.92,
                    'match_type': 'verbatim',
                    'position_start': 23,
                    'position_end': 47,
                },
            ],
            'overall_similarity': 35.0,
        }

        result = run_plagiarism_check(str(self.scan.id))

        self.assertEqual(result['match_count'], 1)
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')
        self.assertEqual(PlagiarismMatch.objects.filter(plagiarism_scan=self.scan).count(), 1)

    @patch('apps.plagiarism.tasks.PlagiarismChecker')
    def test_no_matches_found(self, MockChecker):
        """Check with no matches should complete successfully."""
        from apps.plagiarism.tasks import run_plagiarism_check

        mock_checker = MockChecker.return_value
        mock_checker.check.return_value = {
            'matches': [],
            'overall_similarity': 0.0,
        }

        result = run_plagiarism_check(str(self.scan.id))

        self.assertEqual(result['match_count'], 0)
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')

    def test_nonexistent_scan(self):
        """Task with nonexistent scan should return error."""
        from apps.plagiarism.tasks import run_plagiarism_check

        result = run_plagiarism_check('00000000-0000-0000-0000-000000000000')
        self.assertIn('error', result)


class RunFactCheckTests(TestCase):
    """Tests for the run_fact_check Celery task."""

    def setUp(self):
        """Create a test user and fact check scan."""
        self.user = User.objects.create_user(
            email='fact_task@example.com',
            password='Pass1234!',
        )
        self.scan = FactCheckScan.objects.create(
            user=self.user,
            text='The Earth revolves around the Sun in 365 days.',
            status='pending',
        )

    @patch('apps.plagiarism.tasks.FactChecker')
    def test_successful_check_creates_claims(self, MockChecker):
        """Successful fact check should create FactClaim records."""
        from apps.plagiarism.tasks import run_fact_check

        mock_checker = MockChecker.return_value
        mock_checker.check.return_value = {
            'overall_accuracy': 90.0,
            'claims': [
                {
                    'claim_text': 'The Earth revolves around the Sun in 365 days.',
                    'verification_status': 'verified',
                    'confidence': 0.95,
                    'sources': [{'url': 'https://nasa.gov', 'title': 'NASA'}],
                    'explanation': 'Confirmed by multiple sources.',
                },
            ],
        }

        result = run_fact_check(str(self.scan.id))

        self.assertEqual(result['total_claims'], 1)
        self.assertEqual(result['overall_accuracy'], 90.0)
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.status, 'completed')
        self.assertTrue(FactCheckResult.objects.filter(fact_check_scan=self.scan).exists())
        self.assertEqual(FactClaim.objects.count(), 1)

    def test_nonexistent_scan(self):
        """Task with nonexistent scan should return error."""
        from apps.plagiarism.tasks import run_fact_check

        result = run_fact_check('00000000-0000-0000-0000-000000000000')
        self.assertIn('error', result)
