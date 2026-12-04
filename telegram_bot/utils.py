"""
Detex Telegram Bot — Utility Functions.

Helper functions for API communication and formatting scan results.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from telegram_bot.config import config

logger = logging.getLogger(__name__)


async def create_scan_via_api(text: str, telegram_user_id: int) -> dict[str, Any] | None:
    """
    Create a scan via the Detex API.

    Args:
        text: Text to scan.
        telegram_user_id: Telegram user ID for authentication.

    Returns:
        Scan data dict or None if failed.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f'{config.API_BASE_URL}/api/v1/detection/text/',
                json={'text': text, 'language': 'auto'},
                headers={'X-Telegram-User-Id': str(telegram_user_id)},
                timeout=30,
            )

            if response.status_code in (200, 201):
                return response.json()
            else:
                logger.error('API scan creation failed: %d %s', response.status_code, response.text)
                return None

    except Exception as exc:
        logger.error('API scan request failed: %s', exc)
        return None


async def wait_for_scan_result(scan_id: str, max_wait: int = 30) -> dict[str, Any] | None:
    """
    Poll the API for scan results.

    Args:
        scan_id: UUID of the scan.
        max_wait: Maximum seconds to wait.

    Returns:
        Scan result dict or None if timed out.
    """
    if not scan_id:
        return None

    async with httpx.AsyncClient() as client:
        for _ in range(max_wait):
            try:
                response = await client.get(
                    f'{config.API_BASE_URL}/api/v1/detection/scans/{scan_id}/result/',
                    timeout=10,
                )

                if response.status_code == 200:
                    data = response.json()
                    if data.get('ai_percentage') is not None:
                        return data

            except Exception:
                pass

            await asyncio.sleep(1)

    return None


def format_scan_result_telegram(result: dict[str, Any]) -> str:
    """
    Format scan result for Telegram display.

    Args:
        result: Scan result data dict.

    Returns:
        HTML-formatted string for Telegram.
    """
    ai_pct = result.get('ai_percentage', 0)
    human_pct = result.get('human_percentage', 100)
    classification = result.get('classification', 'unknown')
    confidence = result.get('confidence', 'low')
    processing_ms = result.get('processing_time_ms', 0)

    # Classification emoji
    class_emoji = {
        'human': '✅',
        'ai': '🤖',
        'mixed': '🔶',
        'ai_paraphrased': '🟣',
    }
    emoji = class_emoji.get(classification, '❓')

    # Confidence indicator
    confidence_bar = {
        'high': '🟢 High',
        'medium': '🟡 Medium',
        'low': '🔴 Low',
    }

    # Score bar
    filled = int(ai_pct / 10)
    bar = '█' * filled + '░' * (10 - filled)

    class_labels = {
        'human': 'Human Written',
        'ai': 'AI Detected',
        'mixed': 'Mixed Content',
        'ai_paraphrased': 'AI-Paraphrased',
    }

    text = (
        f'🔍 <b>Detection Results</b>\n\n'
        f'{emoji} <b>{class_labels.get(classification, classification)}</b>\n\n'
        f'🤖 AI: <b>{ai_pct:.1f}%</b>  |  👤 Human: <b>{human_pct:.1f}%</b>\n'
        f'[{bar}]\n\n'
        f'📊 Confidence: {confidence_bar.get(confidence, confidence)}\n'
        f'⏱ Processed in {processing_ms}ms'
    )

    # Add sentence breakdown if available
    sentence_scores = result.get('sentence_scores', [])
    if sentence_scores and len(sentence_scores) <= 10:
        text += '\n\n📝 <b>Sentence Analysis:</b>\n'
        for sent in sentence_scores[:5]:
            score_pct = sent['score'] * 100
            sent_emoji = '🟢' if sent['label'] == 'human' else '🔴' if sent['label'] == 'ai' else '🟡'
            preview = sent['text'][:60] + ('...' if len(sent['text']) > 60 else '')
            text += f'{sent_emoji} {score_pct:.0f}% — {preview}\n'

    return text
