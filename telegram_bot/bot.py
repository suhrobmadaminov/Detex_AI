"""
Detex Telegram Bot — Main Entry Point.

Initializes the bot, dispatcher, middlewares, and handlers.
Supports both polling (development) and webhook (production) modes.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage

from telegram_bot.config import config
from telegram_bot.handlers import start, scan, account, callbacks
from telegram_bot.middlewares.auth import AuthMiddleware
from telegram_bot.middlewares.throttle import ThrottleMiddleware
from telegram_bot.middlewares.logging import LoggingMiddleware

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
logger = logging.getLogger(__name__)


async def main() -> None:
    """Initialize and start the bot."""
    bot = Bot(
        token=config.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = RedisStorage.from_url(
        config.REDIS_URL,
        state_ttl=3600,
        data_ttl=3600,
    )
    dp = Dispatcher(storage=storage)

    # Register middlewares (order matters)
    dp.message.middleware(LoggingMiddleware())
    dp.message.middleware(AuthMiddleware())
    dp.message.middleware(ThrottleMiddleware())

    dp.callback_query.middleware(LoggingMiddleware())
    dp.callback_query.middleware(AuthMiddleware())

    # Register handlers (first match wins)
    dp.include_routers(
        start.router,
        scan.router,
        account.router,
        callbacks.router,
    )

    # Start bot
    logger.info('Starting Detex Telegram Bot...')

    if config.USE_WEBHOOK and config.WEBHOOK_URL:
        logger.info('Setting webhook: %s', config.WEBHOOK_URL)
        await bot.set_webhook(config.WEBHOOK_URL)
    else:
        logger.info('Starting polling mode...')
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
