"""
Command handlers module.

Handles bot commands like /ping, /task, /get_task, etc.
"""

import logging
from aiogram import types
from aiogram.filters import Command
from aiogram.filters.command import CommandObject

logger = logging.getLogger(__name__)


async def ping_handler(message: types.Message):
    """Handle /ping command."""
    await message.answer("pong")


async def task_handler(message: types.Message, command: CommandObject):
    """Handle /task command."""
    args = command.args or ""
    # TODO: Parse task arguments and save to database
    await message.answer(f"Task created: {args}")


async def get_task_handler(message: types.Message):
    """Handle /get_task command."""
    # TODO: Fetch tasks from database and display
    await message.answer("Task list")
