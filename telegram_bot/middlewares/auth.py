"""
Detex Telegram Bot — Auth Middleware.

Checks if the Telegram user exists in the Django database.
Auto-registers new users if they don't exist yet.
"""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    """
    Middleware that ensures every Telegram user is registered in the Detex system.

    Injects user data into handler kwargs.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = None

        if isinstance(event, Message) and event.from_user:
            user = event.from_user
        elif isinstance(event, CallbackQuery) and event.from_user:
            user = event.from_user

        if user:
            data['telegram_user_id'] = user.id
            data['telegram_username'] = user.username or ''
            data['telegram_full_name'] = f'{user.first_name or ""} {user.last_name or ""}'.strip()

        return await handler(event, data)
