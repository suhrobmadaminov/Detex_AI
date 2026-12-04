#!/usr/bin/env python
"""
Detex — Seed Test Data.

Creates test users, scans, and results for development.
Run with: python scripts/seed_test_data.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from django.utils import timezone
from apps.accounts.models import User
from apps.billing.models import Plan, Subscription
from apps.detection.models import Scan, ScanResult


def seed_test_data() -> None:
    """Create test data for development."""

    # Ensure plans exist
    from scripts.seed_plans import seed_plans
    seed_plans()

    # Create test users
    test_users = [
        {'email': 'free@test.com', 'full_name': 'Free User', 'plan': 'free'},
        {'email': 'pro@test.com', 'full_name': 'Pro User', 'plan': 'pro'},
        {'email': 'team@test.com', 'full_name': 'Team Lead', 'plan': 'team'},
    ]

    for user_data in test_users:
        plan_name = user_data.pop('plan')
        user, created = User.objects.get_or_create(
            email=user_data['email'],
            defaults={**user_data, 'is_email_verified': True},
        )
        if created:
            user.set_password('TestPass123')
            user.save()

            plan = Plan.objects.get(name=plan_name)
            Subscription.objects.update_or_create(
                user=user,
                defaults={'plan': plan, 'status': 'active'},
            )
            print(f'  Created: {user.email} ({plan_name})')
        else:
            print(f'  Exists: {user.email}')

    # Create sample scans
    pro_user = User.objects.get(email='pro@test.com')
    sample_texts = [
        (
            "Artificial intelligence has fundamentally transformed the landscape of modern technology. "
            "This unprecedented shift enables remarkable capabilities in data analysis. "
            "Furthermore, the integration of machine learning algorithms has facilitated "
            "comprehensive solutions across various industries. It is important to note that "
            "these advancements have led to significant improvements in efficiency and productivity.",
            85.0,
            'ai',
        ),
        (
            "I went to the store yesterday and bought some groceries. The weather was nice "
            "so I walked instead of driving. My neighbor was out walking her dog and we chatted "
            "for a bit about the upcoming block party. I need to remember to bring potato salad. "
            "When I got home my kid was playing video games as usual.",
            12.0,
            'human',
        ),
    ]

    for text, ai_score, classification in sample_texts:
        scan, created = Scan.objects.get_or_create(
            user=pro_user,
            text=text,
            defaults={
                'scan_type': 'text',
                'status': 'completed',
                'word_count': len(text.split()),
                'character_count': len(text),
                'language_detected': 'en',
                'processing_time_ms': 2340,
            },
        )
        if created:
            ScanResult.objects.create(
                scan=scan,
                ai_percentage=ai_score,
                human_percentage=100 - ai_score,
                classification=classification,
                confidence='high',
                raw_score=ai_score / 100,
                calibrated_score=ai_score / 100,
                sentence_scores=[],
                word_highlights=[],
                layer_details={},
            )
            print(f'  Scan created: {classification} ({ai_score}%)')

    print(f'\n✅ Test data seeded successfully.')


if __name__ == '__main__':
    print('🌱 Seeding test data...\n')
    seed_test_data()
