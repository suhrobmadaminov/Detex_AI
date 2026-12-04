"""
Detex Telegram Bot — Reply Keyboard Builders.
"""

from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Build a reply keyboard with just a Cancel button."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text='❌ Cancel')]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def language_keyboard() -> ReplyKeyboardMarkup:
    """Build a reply keyboard for language selection."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text='🇺🇸 English'),
                KeyboardButton(text='🇷🇺 Русский'),
                KeyboardButton(text='🇺🇿 O\'zbekcha'),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_keyboard() -> ReplyKeyboardMarkup:
    """Build the main persistent reply keyboard."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text='📝 Scan'),
                KeyboardButton(text='✨ Humanize'),
            ],
            [
                KeyboardButton(text='📊 Dashboard'),
                KeyboardButton(text='⚙️ Settings'),
            ],
        ],
        resize_keyboard=True,
    )
