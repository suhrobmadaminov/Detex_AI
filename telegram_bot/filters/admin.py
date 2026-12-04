"""
Detex Telegram Bot — Admin Filter.

Custom filter that checks if the Telegram user is a Detex superadmin.
"""

from __future__ import annotations

import os

from aiogram.filters import Filter
from aiogram.types import Message


class IsSuperAdminFilter(Filter):
    """
    Filter that allows only Detex superadmin users.

    Checks the TELEGRAM_ADMIN_IDS environment variable for authorized user IDs.
    """

    async def __call__(self, message: Message) -> bool:
        """Check if message sender is a superadmin."""
        if not message.from_user:
            return False

        admin_ids_str = os.getenv('TELEGRAM_ADMIN_IDS', '')
        if not admin_ids_str:
            return False

        admin_ids = [int(id_str.strip()) for id_str in admin_ids_str.split(',') if id_str.strip().isdigit()]
        return message.from_user.id in admin_ids
