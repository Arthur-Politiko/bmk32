"""
Callback handlers module.

Handles inline buttons and callbacks.
"""

import logging
from aiogram import types

logger = logging.getLogger(__name__)


async def button_callback_handler(callback_query: types.CallbackQuery):
    """Handle button callback."""
    await callback_query.answer()
    # TODO: Implement callback logic
    await callback_query.message.edit_text("Callback handled")
