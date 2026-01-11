"""
Wekan identity helpers.
"""
from __future__ import annotations

import logging
from typing import Optional

from config import Config
from db import Database
from sources.wekan_client import WekanClient

logger = logging.getLogger(__name__)


def has_email(user: dict, target: str) -> bool:
    """Check if Wekan user payload contains matching email."""
    direct = user.get('email') or user.get('emailAddress')
    if direct and direct.strip().lower() == target:
        return True
    emails = user.get('emails')
    if isinstance(emails, list):
        for entry in emails:
            address = entry.get('address') if isinstance(entry, dict) else None
            if address and address.strip().lower() == target:
                return True
    return False


async def find_user_by_email(email: str) -> Optional[dict]:
    """Try to resolve Wekan user by email."""
    client = None
    try:
        client = WekanClient(
            base_url=Config.WEKAN_BASE_URL,
            username=Config.WEKAN_USERNAME,
            password=Config.WEKAN_PASSWORD,
        )
        await client.login()
        users = await client.list_users()
        target = email.strip().lower()
        for user in users:
            if has_email(user, target):
                return user
    except Exception as e:
        logger.warning(f"Failed to resolve Wekan user by email: {e}")
    finally:
        if client:
            try:
                await client.close()
            except Exception:
                pass
    return None


async def store_identity_mapping(telegram_id: int, wekan_user: dict) -> None:
    """Store Wekan user id mapping for a Telegram user."""
    user_id = wekan_user.get('_id') or wekan_user.get('id')
    if not user_id:
        return
    source_username = wekan_user.get('username') or wekan_user.get('name')
    try:
        conn = await Database.get_connection()
        try:
            await conn.execute("""
                UPDATE user_identities
                SET source = 'wekan',
                    source_user_id = $1,
                    source_username = $2,
                    updated_at = CURRENT_TIMESTAMP
                WHERE sink = 'telegram' AND sink_user_id = $3
            """, user_id, source_username, telegram_id)
        finally:
            await Database.release_connection(conn)
    except Exception as e:
        logger.warning(f"Failed to store Wekan identity mapping: {e}")
