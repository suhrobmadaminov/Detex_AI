"""
Detex — Telegram Notification Service.

Sends notifications to users via the Telegram Bot API using httpx.
Supports scan result and usage warning message types.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from django.conf import settings

logger = logging.getLogger('apps')


class TelegramNotificationService:
    """
    Send formatted messages to Telegram users via the Bot API.

    Requires ``TELEGRAM_BOT_TOKEN`` to be set in Django settings.
    """

    BASE_URL = 'https://api.telegram.org'
    TIMEOUT = 10  # seconds

    def __init__(self) -> None:
        self.bot_token: str = getattr(settings, 'TELEGRAM_BOT_TOKEN', '')
        if not self.bot_token:
            logger.warning(
                'TELEGRAM_BOT_TOKEN is not configured. '
                'Telegram notifications will fail.',
            )

    @property
    def _api_url(self) -> str:
        """Return the base API URL including the bot token."""
        return f'{self.BASE_URL}/bot{self.bot_token}'

    def send_message(
        self,
        telegram_id: str,
        text: str,
        parse_mode: str = 'HTML',
    ) -> dict[str, Any]:
        """
        Send a text message to a Telegram user.

        Args:
            telegram_id: The Telegram chat ID of the recipient.
            text: Message text (HTML formatting supported).
            parse_mode: Telegram parse mode (HTML or Markdown).

        Returns:
            Telegram API response body as a dict.

        Raises:
            httpx.HTTPStatusError: If the Telegram API returns a non-2xx status.
        """
        url = f'{self._api_url}/sendMessage'
        payload = {
            'chat_id': telegram_id,
            'text': text,
            'parse_mode': parse_mode,
            'disable_web_page_preview': True,
        }

        with httpx.Client(timeout=self.TIMEOUT) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        if not data.get('ok'):
            logger.error(
                'Telegram API error for chat %s: %s',
                telegram_id, data.get('description', 'Unknown error'),
            )

        return data

    def send_scan_result(
        self,
        telegram_id: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Send a formatted scan result notification.

        Args:
            telegram_id: Telegram chat ID.
            result: Dict with scan_id, classification, ai_percentage, word_count, etc.

        Returns:
            Telegram API response.
        """
        classification = result.get('classification', 'unknown')
        ai_pct = result.get('ai_percentage', 0)
        scan_id = result.get('scan_id', 'N/A')
        word_count = result.get('word_count', 0)

        emoji = self._classification_emoji(classification)
        frontend_url = getattr(settings, 'FRONTEND_URL', 'https://detex.uz')

        text = (
            f'{emoji} <b>Scan Complete</b>\n\n'
            f'<b>Classification:</b> {classification.replace("_", " ").title()}\n'
            f'<b>AI Score:</b> {ai_pct}%\n'
            f'<b>Words Analyzed:</b> {word_count:,}\n'
            f'<b>Scan ID:</b> <code>{scan_id}</code>\n\n'
            f'<a href="{frontend_url}/scans/{scan_id}">View Full Report</a>'
        )

        return self.send_message(telegram_id=telegram_id, text=text)

    def send_usage_warning(
        self,
        telegram_id: str,
        action: str,
        used: int,
        limit: int,
    ) -> dict[str, Any]:
        """
        Send a usage warning notification.

        Args:
            telegram_id: Telegram chat ID.
            action: Usage action name (e.g. 'scan', 'humanize').
            used: Current usage count.
            limit: Maximum allowed for the billing period.

        Returns:
            Telegram API response.
        """
        percentage = round((used / limit) * 100, 1) if limit > 0 else 100
        frontend_url = getattr(settings, 'FRONTEND_URL', 'https://detex.uz')

        text = (
            f'<b>Usage Warning</b>\n\n'
            f'You have used <b>{used:,}</b> of <b>{limit:,}</b> '
            f'{action} operations (<b>{percentage}%</b>).\n\n'
            f'Consider upgrading your plan to avoid interruptions.\n'
            f'<a href="{frontend_url}/pricing">Upgrade Now</a>'
        )

        return self.send_message(telegram_id=telegram_id, text=text)

    @staticmethod
    def _classification_emoji(classification: str) -> str:
        """Return an emoji indicator based on the classification result."""
        mapping = {
            'ai_generated': '\u26a0\ufe0f',       # warning sign
            'likely_ai': '\U0001f7e1',             # yellow circle
            'mixed': '\U0001f7e0',                 # orange circle
            'likely_human': '\U0001f7e2',          # green circle
            'human_written': '\u2705',             # check mark
        }
        return mapping.get(classification, '\U0001f535')  # blue circle fallback
