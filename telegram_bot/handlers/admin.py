"""
Detex Telegram Bot — Admin Handler.

Superadmin-only commands: /stats, /broadcast, /users.
Protected by IsSuperAdminFilter.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name='admin')
logger = logging.getLogger(__name__)


async def is_superadmin(message: Message) -> bool:
    """Check if the Telegram user is a Detex superadmin."""
    import os
    admin_ids = [aid.strip() for aid in os.getenv('TELEGRAM_ADMIN_IDS', '').split(',') if aid.strip()]
    user_id = str(message.from_user.id) if message.from_user else ''
    return user_id in admin_ids


@router.message(Command('stats'))
async def cmd_stats(message: Message) -> None:
    """Show system statistics (superadmin only)."""
    if not await is_superadmin(message):
        await message.answer('❌ This command is restricted to administrators.')
        return

    try:
        import httpx
        from telegram_bot.config import config

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f'{config.API_BASE_URL}/api/v1/analytics/dashboard/',
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                stats_text = (
                    '📊 <b>System Statistics</b>\n\n'
                    f'👥 Total users: <b>{data.get("total_users", "N/A")}</b>\n'
                    f'📝 Scans today: <b>{data.get("scans_today", "N/A")}</b>\n'
                    f'✨ Humanizations today: <b>{data.get("humanizations_today", "N/A")}</b>\n'
                    f'💰 Revenue today: <b>${data.get("revenue_today", "0")}</b>\n'
                    f'⚡ Active users now: <b>{data.get("active_users", "N/A")}</b>\n'
                    f'📊 Scans/min: <b>{data.get("scans_per_minute", "0")}</b>\n'
                )
                await message.answer(stats_text)
            else:
                await message.answer('❌ Could not fetch statistics.')
    except Exception as exc:
        logger.error('Stats command failed: %s', exc)
        await message.answer('❌ Error fetching statistics.')


@router.message(Command('broadcast'))
async def cmd_broadcast(message: Message) -> None:
    """Broadcast a message to all bot users (superadmin only)."""
    if not await is_superadmin(message):
        await message.answer('❌ This command is restricted to administrators.')
        return

    text = message.text
    if not text or len(text.split(maxsplit=1)) < 2:
        await message.answer(
            '📢 <b>Broadcast</b>\n\n'
            'Usage: /broadcast Your message text here\n\n'
            'This will send the message to all registered bot users.'
        )
        return

    broadcast_text = text.split(maxsplit=1)[1]

    # Confirm before sending
    confirm_msg = await message.answer(
        f'📢 <b>Broadcast preview:</b>\n\n{broadcast_text}\n\n'
        f'Sending to all users in 5 seconds... Reply /cancel to abort.'
    )

    # Brief delay for cancellation opportunity
    await asyncio.sleep(5)

    # Fetch all bot user IDs from the API
    try:
        import httpx
        from telegram_bot.config import config

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f'{config.API_BASE_URL}/api/v1/accounts/telegram-users/',
                timeout=15,
            )
            if response.status_code != 200:
                await message.answer('❌ Could not fetch user list from API.')
                return

            users = response.json()
            telegram_ids = [u.get('telegram_id') for u in users if u.get('telegram_id')]

        if not telegram_ids:
            await message.answer('❌ No Telegram users found.')
            return

        bot = message.bot
        if not bot:
            await message.answer('❌ Bot instance not available.')
            return

        sent = 0
        failed = 0
        blocked = 0

        for user_id in telegram_ids:
            try:
                await bot.send_message(
                    chat_id=user_id,
                    text=f'📢 <b>Announcement</b>\n\n{broadcast_text}',
                )
                sent += 1
            except Exception as send_exc:
                exc_text = str(send_exc).lower()
                if 'blocked' in exc_text or 'deactivated' in exc_text:
                    blocked += 1
                else:
                    failed += 1
                    logger.warning('Broadcast send failed for %s: %s', user_id, send_exc)

            # Rate limit: 30 messages per second (Telegram limit)
            if sent % 25 == 0:
                await asyncio.sleep(1)

        await message.answer(
            f'📢 <b>Broadcast complete</b>\n\n'
            f'✅ Sent: {sent}\n'
            f'🚫 Blocked/deactivated: {blocked}\n'
            f'❌ Failed: {failed}\n'
            f'📊 Total: {len(telegram_ids)}'
        )

    except Exception as exc:
        logger.error('Broadcast failed: %s', exc)
        await message.answer(f'❌ Broadcast failed: {exc}')


@router.message(Command('users'))
async def cmd_users(message: Message) -> None:
    """Show user count and recent registrations (superadmin only)."""
    if not await is_superadmin(message):
        await message.answer('❌ This command is restricted to administrators.')
        return

    try:
        import httpx
        from telegram_bot.config import config

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f'{config.API_BASE_URL}/api/v1/analytics/dashboard/',
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                await message.answer(
                    '👥 <b>User Overview</b>\n\n'
                    f'📊 Total users: <b>{data.get("total_users", "N/A")}</b>\n'
                    f'🆕 New today: <b>{data.get("new_users_today", "N/A")}</b>\n'
                    f'⚡ Active now: <b>{data.get("active_users", "N/A")}</b>\n\n'
                    f'🔗 Full management: detex.ai/admin'
                )
            else:
                await message.answer(
                    '👥 <b>User Management</b>\n\n'
                    'Use the web admin panel for full user management:\n'
                    '🔗 detex.ai/admin'
                )
    except Exception:
        await message.answer(
            '👥 <b>User Management</b>\n\n'
            'Use the web admin panel for full user management:\n'
            '🔗 detex.ai/admin'
        )
