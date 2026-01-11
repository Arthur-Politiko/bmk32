"""
Source synchronization runner.

Periodically syncs configured sources and sends notifications.
"""
import asyncio
import logging
from aiogram import Bot

from config import Config
from services.source_sync_service import SourceSyncService
from app_state import AppState

logger = logging.getLogger(__name__)

async def start_periodic_sync(bot: Bot):
    """Start the periodic source sync loop as a background task."""
    logger.info("Starting source sync loop")
    
    source_names = Config.SOURCE_NAMES or []
    if not source_names:
        logger.warning("No sources configured; skipping source sync")
        return

    if not Config.TG_GROUP_CHAT_ID:
        logger.warning("TG_GROUP_CHAT_ID is not set; won't post notifications")
        for source_name in source_names:
            AppState.mark_source_ok(source_name)
        return

    tasks = []
    for source_name in source_names:
        if source_name == "wekan" and not Config.WEKAN_BASE_URL:
            logger.info("WEKAN_BASE_URL not configured; skipping source=%s", source_name)
            AppState.mark_source_ok(source_name)
            continue
        try:
            logger.info("Creating source sync service for %s", source_name)
            sync_service = SourceSyncService(source_name=source_name, telegram_bot=bot)
            tasks.append(asyncio.create_task(sync_service.sync_loop()))
        except Exception as e:
            logger.error("Failed to start source=%s: %s", source_name, e)
            AppState.mark_source_error(source_name, str(e))

    if not tasks:
        return

    try:
        logger.info("Starting source sync loops: %s", ", ".join(source_names))
        await asyncio.gather(*tasks)
    except Exception as e:
        logger.error(f"Source sync loop failed: {e}")
