"""
Detex Telegram Bot — WebApp Configuration.

WebApp URL config and initData HMAC-SHA-256 validation.
"""

from __future__ import annotations

import hashlib
import hmac
import urllib.parse
from typing import Any

from telegram_bot.config import config

WEBAPP_URL = config.WEBAPP_URL


def validate_init_data(init_data: str, bot_token: str | None = None) -> bool:
    """
    Validate Telegram Web App initData using HMAC-SHA-256.

    This ensures the data was sent by a genuine Telegram client
    and hasn't been tampered with.

    Args:
        init_data: The initData string from Telegram.WebApp.initData.
        bot_token: Bot token for HMAC verification. Defaults to config.

    Returns:
        True if the initData is valid and authentic.
    """
    if not bot_token:
        bot_token = config.TELEGRAM_BOT_TOKEN

    if not init_data or not bot_token:
        return False

    try:
        parsed = dict(urllib.parse.parse_qsl(init_data))
        received_hash = parsed.pop('hash', None)

        if not received_hash:
            return False

        # Build data_check_string (sorted key=value pairs joined by newline)
        data_check_string = '\n'.join(
            f'{k}={v}' for k, v in sorted(parsed.items())
        )

        # Compute HMAC-SHA-256
        secret_key = hmac.new(
            b'WebAppData',
            bot_token.encode('utf-8'),
            hashlib.sha256,
        ).digest()

        computed_hash = hmac.new(
            secret_key,
            data_check_string.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(computed_hash, received_hash)

    except Exception:
        return False


def parse_init_data(init_data: str) -> dict[str, Any]:
    """
    Parse Telegram initData string into a dict.

    Args:
        init_data: The initData string.

    Returns:
        Dict with parsed fields (user, auth_date, hash, etc).
    """
    import json

    parsed = dict(urllib.parse.parse_qsl(init_data))

    # Parse user JSON if present
    user_str = parsed.get('user')
    if user_str:
        try:
            parsed['user'] = json.loads(user_str)
        except json.JSONDecodeError:
            pass

    return parsed
