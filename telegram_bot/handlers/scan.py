"""
Detex Telegram Bot — Scan Handler.

Handles /scan command, text messages, and file uploads for AI detection.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from telegram_bot.states.scan import ScanStates
from telegram_bot.utils import create_scan_via_api, wait_for_scan_result, format_scan_result_telegram

router = Router(name='scan')
logger = logging.getLogger(__name__)


@router.message(Command('scan'))
async def cmd_scan(message: Message, state: FSMContext) -> None:
    """Prompt user to send text for scanning."""
    await message.answer(
        '📝 <b>Send me text to scan for AI</b>\n\n'
        'You can:\n'
        '• Type or paste text directly\n'
        '• Forward a message\n'
        '• Send a document (PDF, DOCX, TXT)\n\n'
        'Minimum 50 words for reliable detection.',
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text='❌ Cancel')]],
            resize_keyboard=True,
        ),
    )
    await state.set_state(ScanStates.waiting_for_text)


@router.message(ScanStates.waiting_for_text, F.text == '❌ Cancel')
async def cancel_scan(message: Message, state: FSMContext) -> None:
    """Cancel the scan operation."""
    await state.clear()
    await message.answer(
        '❌ Scan canceled.',
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(ScanStates.waiting_for_text, F.text)
async def process_scan_text(message: Message, state: FSMContext) -> None:
    """Process text message for AI detection scan."""
    text = message.text or ''
    word_count = len(text.split())

    if word_count < 50:
        await message.answer(
            f'⚠️ Text too short ({word_count} words). '
            f'Minimum 50 words for reliable detection.\n\n'
            f'Please send a longer text or /scan to try again.'
        )
        return

    # Send processing message
    processing_msg = await message.answer(
        '🔍 <b>Analyzing your text...</b>\n\n'
        '⏳ Running detection layers...'
    )

    try:
        # Create scan via API
        user_id = message.from_user.id if message.from_user else 0
        scan_data = await create_scan_via_api(text, user_id)

        if not scan_data:
            await processing_msg.edit_text(
                '❌ <b>Scan failed</b>\n\n'
                'Sorry, something went wrong. Please try again later.'
            )
            await state.clear()
            return

        # Poll for result
        result = await wait_for_scan_result(scan_data.get('id', ''))

        if result:
            result_text = format_scan_result_telegram(result)
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text='📝 Scan Another', callback_data='action:scan')],
            ])
            await processing_msg.edit_text(result_text, reply_markup=keyboard)
        else:
            await processing_msg.edit_text(
                '⏳ <b>Processing is taking longer than expected</b>\n\n'
                'Your scan is still being processed. Results will be available in the web app.'
            )

    except Exception as exc:
        logger.error('Scan processing failed: %s', exc)
        await processing_msg.edit_text(
            '❌ <b>Scan failed</b>\n\nPlease try again later.'
        )

    await state.clear()


@router.message(ScanStates.waiting_for_text, F.document)
async def process_scan_file(message: Message, state: FSMContext) -> None:
    """Process uploaded file for AI detection scan."""
    doc = message.document
    if not doc:
        return

    # Check file size (50MB max)
    max_size = 50 * 1024 * 1024
    if doc.file_size and doc.file_size > max_size:
        await message.answer('❌ File too large. Maximum 50MB.')
        return

    # Check file type
    filename = doc.file_name or ''
    allowed_extensions = {'.pdf', '.docx', '.doc', '.txt', '.md'}
    file_ext = Path(filename).suffix.lower()
    if file_ext not in allowed_extensions:
        await message.answer(
            f'❌ Unsupported file type: {filename}\n'
            f'Supported: PDF, DOCX, DOC, TXT, MD'
        )
        return

    processing_msg = await message.answer(
        f'📎 <b>Processing file:</b> {filename}\n\n'
        f'⏳ Extracting text and scanning...'
    )

    try:
        # Download file from Telegram
        bot = message.bot
        if not bot:
            raise RuntimeError('Bot instance not available')

        file_info = await bot.get_file(doc.file_id)
        if not file_info.file_path:
            raise RuntimeError('Could not get file path from Telegram')

        # Download to temporary file
        with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as tmp:
            await bot.download_file(file_info.file_path, destination=tmp)
            tmp_path = tmp.name

        # Upload file to Detex API for scanning
        import httpx
        from telegram_bot.config import config

        user_id = message.from_user.id if message.from_user else 0

        async with httpx.AsyncClient(timeout=60) as client:
            with open(tmp_path, 'rb') as f:
                response = await client.post(
                    f'{config.API_BASE_URL}/api/v1/detection/scan/file/',
                    files={'file': (filename, f, 'application/octet-stream')},
                    data={'language': 'auto'},
                    headers={'X-Telegram-User-Id': str(user_id)},
                )

        # Clean up temp file
        Path(tmp_path).unlink(missing_ok=True)

        if response.status_code in (200, 201):
            scan_data = response.json()
            scan_id = scan_data.get('id', '')

            await processing_msg.edit_text(
                f'📎 <b>File received:</b> {filename}\n'
                f'📊 Words extracted: {scan_data.get("word_count", "?")}\n\n'
                f'⏳ Running AI detection...'
            )

            # Poll for result
            result = await wait_for_scan_result(scan_id)

            if result:
                result_text = format_scan_result_telegram(result)
                from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text='📝 Scan Another', callback_data='action:scan')],
                ])
                await processing_msg.edit_text(result_text, reply_markup=keyboard)
            else:
                await processing_msg.edit_text(
                    '⏳ <b>Processing is taking longer than expected</b>\n\n'
                    'Results will be available in the web app.'
                )
        else:
            error_msg = 'Could not process the file.'
            try:
                err_data = response.json()
                error_msg = err_data.get('error', {}).get('message', error_msg)
            except Exception:
                pass
            await processing_msg.edit_text(f'❌ <b>File scan failed</b>\n\n{error_msg}')

    except Exception as exc:
        logger.error('File scan processing failed: %s', exc)
        await processing_msg.edit_text(
            f'❌ <b>File scan failed</b>\n\n'
            f'Could not process the file. Please try pasting the text directly.'
        )
        # Clean up temp file on error
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except (NameError, OSError):
            pass

    await state.clear()
