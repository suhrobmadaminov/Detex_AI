"""
Detex Telegram Bot — Inline Keyboard Builders.
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from telegram_bot.config import config


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Build the main menu inline keyboard."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='📝 Scan Text', callback_data='action:scan')],
        [InlineKeyboardButton(text='✨ Humanize', callback_data='action:humanize')],
        [
            InlineKeyboardButton(text='📊 Dashboard', callback_data='action:dashboard'),
            InlineKeyboardButton(text='⚙️ Settings', callback_data='action:settings'),
        ],
        [InlineKeyboardButton(
            text='🌐 Open Full App',
            web_app=WebAppInfo(url=config.WEBAPP_URL),
        )],
    ])


def scan_result_keyboard(scan_id: str) -> InlineKeyboardMarkup:
    """Build keyboard for scan result actions."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='✨ Humanize This', callback_data=f'humanize:{scan_id}')],
        [InlineKeyboardButton(text='📄 PDF Report', callback_data=f'report:{scan_id}')],
        [InlineKeyboardButton(text='📝 Scan Another', callback_data='action:scan')],
    ])
