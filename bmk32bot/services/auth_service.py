"""
Authorization helpers for admin-only commands.
"""

from aiogram import types

from config import Config


def is_admin(user_id: int, config: Config = Config) -> bool:
    """Check whether the user id is listed as an admin."""
    return user_id in config.ADMIN_USER_IDS


async def require_admin(message: types.Message, config: Config = Config) -> bool:
    """Ensure the current user is an admin or reply with a denial."""
    if is_admin(message.from_user.id, config=config):
        return True
    await message.answer("⛔ Недостаточно прав")
    return False
