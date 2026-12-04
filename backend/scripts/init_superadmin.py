#!/usr/bin/env python
"""
Detex — Initialize Superadmin.

Creates the initial Superadmin user from environment variables.
Run with: python scripts/init_superadmin.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django  # noqa: E402
django.setup()

from apps.accounts.models import User  # noqa: E402


def init_superadmin() -> None:
    """Create or update the Superadmin user."""
    email = os.environ.get('SUPERADMIN_EMAIL', 'admin@detex.ai')
    password = os.environ.get('SUPERADMIN_PASSWORD', '')

    if not password:
        print('❌ SUPERADMIN_PASSWORD environment variable is required.')
        sys.exit(1)

    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            'full_name': 'Detex Admin',
            'is_staff': True,
            'is_superuser': True,
            'is_superadmin': True,
            'is_email_verified': True,
        },
    )

    if created:
        user.set_password(password)
        user.save()
        print(f'✅ Superadmin created: {email}')
    else:
        print(f'ℹ️  Superadmin already exists: {email}')


if __name__ == '__main__':
    print('🔐 Initializing Superadmin...\n')
    init_superadmin()
