#!/usr/bin/env python
"""
Detex — Seed Billing Plans.

Creates the 5 subscription plans in the database.
Run with: python scripts/seed_plans.py
"""

import os
import sys
from pathlib import Path

# Setup Django
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django  # noqa: E402
django.setup()

from apps.billing.models import Plan  # noqa: E402


PLANS = [
    {
        'name': 'free',
        'display_name': 'Free',
        'description': 'Get started with basic AI detection. 5 scans per day.',
        'price_monthly': 0,
        'price_yearly': 0,
        'scans_per_day': 5,
        'words_per_month': 10000,
        'humanize_words_per_month': 0,
        'media_files_per_month': 0,
        'plagiarism_checks_per_month': 0,
        'fact_checks_per_month': 0,
        'api_requests_per_day': 0,
        'api_keys_limit': 0,
        'team_seats': 1,
        'has_humanizer': False,
        'has_media_analysis': False,
        'has_plagiarism': False,
        'has_fact_check': False,
        'has_api_access': False,
        'has_word_highlight': False,
        'has_layer_breakdown': False,
        'has_style_fingerprint': False,
        'has_pdf_reports': False,
        'has_certificate': False,
        'has_chrome_extension': False,
        'has_seo_optimizer': False,
        'has_geo_optimizer': False,
        'data_retention_days': 7,
        'sort_order': 0,
    },
    {
        'name': 'pro',
        'display_name': 'Pro',
        'description': 'Unlimited scans, humanizer, and advanced features for professionals.',
        'price_monthly': 12.99,
        'price_yearly': 119.88,
        'scans_per_day': -1,
        'words_per_month': 300000,
        'humanize_words_per_month': 100000,
        'media_files_per_month': 10,
        'plagiarism_checks_per_month': 50,
        'fact_checks_per_month': 30,
        'api_requests_per_day': 1000,
        'api_keys_limit': 1,
        'team_seats': 1,
        'has_humanizer': True,
        'has_media_analysis': True,
        'has_plagiarism': True,
        'has_fact_check': True,
        'has_api_access': True,
        'has_word_highlight': True,
        'has_layer_breakdown': True,
        'has_style_fingerprint': False,
        'has_pdf_reports': True,
        'has_certificate': False,
        'has_chrome_extension': True,
        'has_seo_optimizer': True,
        'has_geo_optimizer': False,
        'data_retention_days': 90,
        'sort_order': 1,
    },
    {
        'name': 'team',
        'display_name': 'Team',
        'description': 'Collaboration features for teams and agencies. 5 seats included.',
        'price_monthly': 29.99,
        'price_yearly': 299.88,
        'scans_per_day': -1,
        'words_per_month': 1000000,
        'humanize_words_per_month': 500000,
        'media_files_per_month': 50,
        'plagiarism_checks_per_month': 200,
        'fact_checks_per_month': 100,
        'api_requests_per_day': 5000,
        'api_keys_limit': 5,
        'team_seats': 5,
        'has_humanizer': True,
        'has_media_analysis': True,
        'has_plagiarism': True,
        'has_fact_check': True,
        'has_api_access': True,
        'has_word_highlight': True,
        'has_layer_breakdown': True,
        'has_style_fingerprint': True,
        'has_pdf_reports': True,
        'has_certificate': True,
        'has_chrome_extension': True,
        'has_seo_optimizer': True,
        'has_geo_optimizer': True,
        'data_retention_days': 365,
        'sort_order': 2,
    },
    {
        'name': 'education',
        'display_name': 'Education',
        'description': 'For universities and schools. Per-student pricing with class management.',
        'price_monthly': 4.99,
        'price_yearly': 47.88,
        'scans_per_day': -1,
        'words_per_month': 200000,
        'humanize_words_per_month': 50000,
        'media_files_per_month': 0,
        'plagiarism_checks_per_month': 100,
        'fact_checks_per_month': 0,
        'api_requests_per_day': 2000,
        'api_keys_limit': 1,
        'team_seats': 30,
        'has_humanizer': True,
        'has_media_analysis': False,
        'has_plagiarism': True,
        'has_fact_check': False,
        'has_api_access': True,
        'has_word_highlight': False,
        'has_layer_breakdown': False,
        'has_style_fingerprint': False,
        'has_pdf_reports': True,
        'has_certificate': False,
        'has_chrome_extension': True,
        'has_seo_optimizer': False,
        'has_geo_optimizer': False,
        'data_retention_days': 365,
        'sort_order': 3,
    },
    {
        'name': 'enterprise',
        'display_name': 'Enterprise',
        'description': 'Custom solutions for large organizations. Dedicated support and SLA.',
        'price_monthly': 0,
        'price_yearly': 0,
        'scans_per_day': -1,
        'words_per_month': -1,
        'humanize_words_per_month': -1,
        'media_files_per_month': -1,
        'plagiarism_checks_per_month': -1,
        'fact_checks_per_month': -1,
        'api_requests_per_day': -1,
        'api_keys_limit': -1,
        'team_seats': -1,
        'has_humanizer': True,
        'has_media_analysis': True,
        'has_plagiarism': True,
        'has_fact_check': True,
        'has_api_access': True,
        'has_word_highlight': True,
        'has_layer_breakdown': True,
        'has_style_fingerprint': True,
        'has_pdf_reports': True,
        'has_certificate': True,
        'has_chrome_extension': True,
        'has_seo_optimizer': True,
        'has_geo_optimizer': True,
        'data_retention_days': -1,
        'sort_order': 4,
    },
]


def seed_plans() -> None:
    """Create or update all subscription plans."""
    for plan_data in PLANS:
        name = plan_data['name']
        plan, created = Plan.objects.update_or_create(
            name=name,
            defaults=plan_data,
        )
        action = 'Created' if created else 'Updated'
        print(f'  {action}: {plan.display_name} (${plan.price_monthly}/mo)')

    print(f'\n✅ {len(PLANS)} plans seeded successfully.')


if __name__ == '__main__':
    print('🌱 Seeding billing plans...\n')
    seed_plans()
