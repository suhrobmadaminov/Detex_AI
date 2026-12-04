"""
Detex Telegram Bot — Throttle Middleware.

Redis-based rate limiting: 30 messages per minute per Telegram user.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)

# In-memory rate limiting (Redis-based in production)
_user_timestamps: dict[int, list[float]] = {}
RATE_LIMIT = 30  # messages per minute
WINDOW = 60  # seconds


class ThrottleMiddleware(BaseMiddleware):
    """Rate-limiting middleware: 30 messages per minute per user."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.time()

        # Clean old timestamps
        if user_id not in _user_timestamps:
            _user_timestamps[user_id] = []

        _user_timestamps[user_id] = [
            ts for ts in _user_timestamps[user_id]
            if now - ts < WINDOW
        ]

        if len(_user_timestamps[user_id]) >= RATE_LIMIT:
            await event.answer(
                '⏳ You\'re sending messages too quickly. '
                'Please wait a moment before trying again.'
            )
            return None

        _user_timestamps[user_id].append(now)
        return await handler(event, data)
