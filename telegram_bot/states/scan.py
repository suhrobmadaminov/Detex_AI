"""
Detex Telegram Bot — FSM States for Scanning.
"""

from aiogram.fsm.state import State, StatesGroup


class ScanStates(StatesGroup):
    """FSM states for the scan flow."""

    waiting_for_text = State()
    waiting_for_file = State()
    processing = State()
