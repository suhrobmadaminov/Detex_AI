"""
Detex Telegram Bot — Start Handler.

Handles /start and /help commands with welcome message and inline keyboard.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from telegram_bot.config import config

router = Router(name='start')


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Send welcome message with action buttons."""
    user_name = message.from_user.first_name if message.from_user else 'friend'

    welcome_text = (
        f'👋 <b>Welcome to Detex, {user_name}!</b>\n\n'
        '🔍 <b>Detex</b> — The Gold Standard in AI Detection\n\n'
        'I can help you:\n'
        '• Detect AI-generated text with 99%+ accuracy\n'
        '• Humanize AI text to sound natural\n'
        '• Check for plagiarism\n'
        '• Analyze images, audio, and video\n\n'
        'Send me any text to scan it instantly, or use the buttons below:'
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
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

    await message.answer(welcome_text, reply_markup=keyboard)


@router.message(Command('help'))
async def cmd_help(message: Message) -> None:
    """Send help message with command list."""
    help_text = (
        '📖 <b>Detex Bot Commands</b>\n\n'
        '/start — Welcome message & main menu\n'
        '/scan — Scan text for AI content\n'
        '/balance — Check your usage & plan\n'
        '/plan — View your subscription plan\n'
        '/help — Show this help message\n\n'
        '💡 <b>Quick Scan:</b> Just send me any text message '
        'and I\'ll scan it for AI content automatically!\n\n'
        '📎 <b>File Scan:</b> Send me a PDF, DOCX, or TXT file '
        'to extract and scan the text.\n\n'
        '🌐 Use the Web App button for the full experience.'
    )

    await message.answer(help_text)
