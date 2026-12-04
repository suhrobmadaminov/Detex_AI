"""
Detex Telegram Bot — Account Handler.

Handles /balance, /plan, /settings, and /history commands.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name='account')


@router.message(Command('balance'))
async def cmd_balance(message: Message) -> None:
    """Show current usage and plan information."""
    await message.answer(
        '📊 <b>Your Usage</b>\n\n'
        '📝 Scans today: <b>0 / 5</b>\n'
        '📄 Words this month: <b>0 / 10,000</b>\n'
        '✨ Humanizations: <b>0 / 0</b>\n\n'
        '💳 Plan: <b>Free</b>\n\n'
        'Upgrade to Pro for unlimited scans: /plan'
    )


@router.message(Command('plan'))
async def cmd_plan(message: Message) -> None:
    """Show subscription plan details."""
    await message.answer(
        '💎 <b>Your Plan: Free</b>\n\n'
        '✅ 5 scans per day\n'
        '✅ 10,000 words/month\n'
        '✅ Basic sentence highlighting\n'
        '❌ Humanizer\n'
        '❌ File upload\n'
        '❌ Word-level highlights\n'
        '❌ PDF reports\n\n'
        '🚀 <b>Upgrade to Pro — $12.99/month</b>\n'
        '• Unlimited scans\n'
        '• 300K words/month\n'
        '• AI Humanizer\n'
        '• All advanced features\n\n'
        '➡️ Upgrade at detex.ai/pricing'
    )


@router.message(Command('history'))
async def cmd_history(message: Message) -> None:
    """Show recent scan history."""
    await message.answer(
        '📋 <b>Recent Scans</b>\n\n'
        'No scans yet. Send me text to start scanning!\n\n'
        'Use /scan to begin.'
    )
