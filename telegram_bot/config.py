"""
Detex Telegram Bot — Configuration.

Loads settings from environment variables.
"""

from __future__ import annotations

from dataclasses import dataclass

from environs import Env


@dataclass(frozen=True)
class BotConfig:
    """Bot configuration loaded from environment variables."""

    TELEGRAM_BOT_TOKEN: str
    REDIS_URL: str
    API_BASE_URL: str
    WEBAPP_URL: str
    WEBHOOK_URL: str
    USE_WEBHOOK: bool


def load_config() -> BotConfig:
    """Load bot configuration from environment."""
    env = Env()
    env.read_env()

    return BotConfig(
        TELEGRAM_BOT_TOKEN=env.str('TELEGRAM_BOT_TOKEN'),
        REDIS_URL=env.str('REDIS_URL', 'redis://localhost:6379'),
        API_BASE_URL=env.str('API_BASE_URL', 'http://web:8000'),
        WEBAPP_URL=env.str('TELEGRAM_WEBAPP_URL', 'https://webapp.detex.ai'),
        WEBHOOK_URL=env.str('TELEGRAM_WEBHOOK_URL', ''),
        USE_WEBHOOK=env.bool('USE_WEBHOOK', False),
    )


config = load_config()
