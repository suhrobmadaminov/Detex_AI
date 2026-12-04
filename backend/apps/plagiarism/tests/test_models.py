"""
Detex — Plagiarism Model Tests.

Tests for PlagiarismScan, PlagiarismMatch, FactCheckScan, and FactClaim.
"""

from django.test import TestCase

from apps.accounts.models import User
from apps.plagiarism.models import (
    FactCheckResult,
    FactCheckScan,
    FactClaim,
    PlagiarismMatch,
    PlagiarismScan,
)


class PlagiarismScanModelTests(TestCase):
    """Tests for the PlagiarismScan model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='plag@example.com',
            password='Pass1234!',
        )

    def test_create_plagiarism_scan(self):
        """A PlagiarismScan should be created with default values."""
        scan = PlagiarismScan.objects.create(
            user=self.user,
            text='This text needs to be checked for plagiarism.',
            word_count=8,
        )
        self.assertEqual(scan.status, 'pending')
        self.assertEqual(scan.user, self.user)
        self.assertIsNotNone(scan.id)

    def test_overall_similarity_no_matches(self):
        """Overall similarity with no matches should be 0."""
        scan = PlagiarismScan.objects.create(
            user=self.user,
            text='Original text.',
            word_count=2,
        )
        self.assertEqual(scan.overall_similarity, 0.0)

    def test_overall_similarity_with_matches(self):
        """Overall similarity should reflect matched text coverage."""
        scan = PlagiarismScan.objects.create(
            user=self.user,
            text='This is some text that was copied from somewhere else.',
            word_count=10,
        )
        PlagiarismMatch.objects.create(
            plagiarism_scan=scan,
            matched_text='some text',
            similarity_score=0.95,
            match_type='verbatim',
            position_start=8,
            position_end=17,
        )
        self.assertGreater(scan.overall_similarity, 0.0)


class PlagiarismMatchModelTests(TestCase):
    """Tests for the PlagiarismMatch model."""

    def setUp(self):
        """Create a test scan."""
        self.user = User.objects.create_user(
            email='pmatch@example.com',
            password='Pass1234!',
        )
        self.scan = PlagiarismScan.objects.create(
            user=self.user,
            text='Some text to check.',
        )

    def test_create_match(self):
        """A PlagiarismMatch should be created with all fields."""
        match = PlagiarismMatch.objects.create(
            plagiarism_scan=self.scan,
            matched_text='Some text',
            source_url='https://example.com/source',
            source_title='Source Page',
            similarity_score=0.92,
            match_type='verbatim',
            position_start=0,
            position_end=9,
        )
        self.assertEqual(match.similarity_score, 0.92)
        self.assertEqual(match.match_type, 'verbatim')

    def test_match_relationship(self):
        """Matches should be linked to their scan."""
        PlagiarismMatch.objects.create(
            plagiarism_scan=self.scan,
            matched_text='text',
            similarity_score=0.8,
            position_start=5,
            position_end=9,
        )
        self.assertEqual(self.scan.matches.count(), 1)


class FactCheckScanModelTests(TestCase):
    """Tests for the FactCheckScan model."""

    def setUp(self):
        """Create a test user."""
        self.user = User.objects.create_user(
            email='fact@example.com',
            password='Pass1234!',
        )

    def test_create_fact_check_scan(self):
        """A FactCheckScan should be created with default values."""
        scan = FactCheckScan.objects.create(
            user=self.user,
            text='The Earth revolves around the Sun.',
        )
        self.assertEqual(scan.status, 'pending')
        self.assertIsNotNone(scan.id)

    def test_fact_check_str(self):
        """String representation should include status."""
        scan = FactCheckScan.objects.create(
            user=self.user,
            text='Water boils at 100 degrees Celsius.',
        )
        self.assertIn('pending', str(scan))


class FactClaimModelTests(TestCase):
    """Tests for the FactClaim model."""

    def setUp(self):
        """Create test scan and result."""
        self.user = User.objects.create_user(
            email='claim@example.com',
            password='Pass1234!',
        )
        self.scan = FactCheckScan.objects.create(
            user=self.user,
            text='Test claims.',
            status='completed',
        )
        self.result = FactCheckResult.objects.create(
            fact_check_scan=self.scan,
            overall_accuracy=85.0,
        )

    def test_create_fact_claim(self):
        """A FactClaim should be created with all fields."""
        claim = FactClaim.objects.create(
            fact_check=self.result,
            claim_text='The Earth is the third planet from the Sun.',
            verification_status='verified',
            confidence=0.95,
            sources=[{'url': 'https://nasa.gov', 'title': 'NASA'}],
            explanation='Confirmed by NASA.',
        )
        self.assertEqual(claim.verification_status, 'verified')
        self.assertEqual(claim.confidence, 0.95)

    def test_claims_linked_to_result(self):
        """Claims should be linked to their FactCheckResult."""
        FactClaim.objects.create(
            fact_check=self.result,
            claim_text='Claim 1.',
            verification_status='verified',
            confidence=0.9,
        )
        FactClaim.objects.create(
            fact_check=self.result,
            claim_text='Claim 2.',
            verification_status='unverified',
            confidence=0.3,
        )
        self.assertEqual(self.result.claims.count(), 2)
