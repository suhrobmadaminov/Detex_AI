"""
Detex Telegram Bot — Callback Query Handler.

Handles all inline keyboard button callbacks.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from telegram_bot.states.scan import ScanStates

router = Router(name='callbacks')


@router.callback_query(F.data == 'action:scan')
async def callback_scan(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle 'Scan Text' button press."""
    await callback.answer()
    await callback.message.answer(
        '📝 <b>Send me text to scan for AI</b>\n\n'
        'Paste or type your text (minimum 50 words).'
    )
    await state.set_state(ScanStates.waiting_for_text)


@router.callback_query(F.data == 'action:humanize')
async def callback_humanize(callback: CallbackQuery) -> None:
    """Handle 'Humanize' button press."""
    await callback.answer()
    await callback.message.answer(
        '✨ <b>Humanizer</b>\n\n'
        'The Humanizer is available on Pro and Team plans.\n\n'
        'Upgrade at detex.ai/pricing to access this feature.'
    )


@router.callback_query(F.data == 'action:dashboard')
async def callback_dashboard(callback: CallbackQuery) -> None:
    """Handle 'Dashboard' button press."""
    await callback.answer()
    await callback.message.answer(
        '📊 <b>Your Dashboard</b>\n\n'
        '📝 Scans today: <b>0 / 5</b>\n'
        '📄 Words this month: <b>0 / 10,000</b>\n'
        '💳 Plan: <b>Free</b>\n\n'
        'Visit detex.ai/dashboard for the full dashboard.'
    )


@router.callback_query(F.data == 'action:settings')
async def callback_settings(callback: CallbackQuery) -> None:
    """Handle 'Settings' button press."""
    await callback.answer()
    await callback.message.answer(
        '⚙️ <b>Settings</b>\n\n'
        'Manage your settings at detex.ai/settings\n\n'
        '🌍 Language: English\n'
        '📧 Email notifications: On\n'
        '🔔 Telegram notifications: On'
    )
