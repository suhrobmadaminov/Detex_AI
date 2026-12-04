"""
Detex Telegram Bot — Logging Middleware.

Logs all incoming messages and callback queries.
"""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    """Middleware that logs all incoming events."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message):
            user = event.from_user
            user_info = f'{user.id} (@{user.username})' if user else 'unknown'
            text_preview = (event.text or '')[:50]
            logger.info('Message from %s: %s', user_info, text_preview)

        elif isinstance(event, CallbackQuery):
            user = event.from_user
            user_info = f'{user.id} (@{user.username})' if user else 'unknown'
            logger.info('Callback from %s: %s', user_info, event.data)

        try:
            return await handler(event, data)
        except Exception as exc:
            logger.error('Handler error: %s', exc, exc_info=True)
            raise
