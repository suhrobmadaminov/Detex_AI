"""
Detex Telegram Bot — Help Handler.

Handles /help command with command list and FAQ links.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name='help')


@router.message(Command('help'))
async def cmd_help(message: Message) -> None:
    """Send help message with full command list and usage info."""
    help_text = (
        '📖 <b>Detex Bot — Help</b>\n\n'
        '<b>Commands:</b>\n'
        '/start — Main menu with action buttons\n'
        '/scan — Scan text for AI-generated content\n'
        '/humanize — Humanize AI text (Pro+ plans)\n'
        '/balance — View your current usage and limits\n'
        '/plan — View your subscription plan details\n'
        '/history — View your recent scan history\n'
        '/settings — Manage notification preferences\n'
        '/help — Show this help message\n\n'
        '<b>Quick Scan:</b>\n'
        'Just send me any text message (50+ words) and '
        "I'll scan it for AI content automatically!\n\n"
        '<b>File Scan:</b>\n'
        'Send a PDF, DOCX, or TXT file to extract and scan the text.\n\n'
        '<b>Web App:</b>\n'
        'Use the "Open Full App" button for the complete Detex experience '
        'with all features.\n\n'
        '<b>Need help?</b>\n'
        '• Visit <a href="https://detex.ai/help">detex.ai/help</a>\n'
        '• Email: support@detex.ai'
    )

    await message.answer(help_text, disable_web_page_preview=True)
