"""
Source synchronization service.

Coordinates source adapter, task sync engine, and notifications.
"""
import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot

from app_state import AppState
from config import Config
from db.task_repo import TaskRepo
from services.task_notification_service import (
    notify_new_assignments,
    notify_due_soon,
    notify_overdue,
)
from services.task_sync_service import TaskSyncService
from sources.registry import get_adapter

logger = logging.getLogger(__name__)


class SourceSyncService:
    """Service for synchronizing source tasks using adapter + sync engine."""

    def __init__(self, source_name: str = "wekan", telegram_bot: Bot = None):
        self.source_name = source_name
        adapter_cls = get_adapter(source_name)
        if not adapter_cls:
            raise ValueError(f"Unknown source adapter: {source_name}")
        self.adapter = adapter_cls()
        self.repo = TaskRepo(source=source_name)
        self.task_sync = TaskSyncService(self.adapter, self.repo)
        self.telegram_bot = telegram_bot
        self.ignore_deadline_after = timedelta(days=Config.DEADLINE_IGNORE_AFTER_DAYS)

    async def sync_loop(self):
        """Main synchronization loop."""
        if self.source_name == "wekan" and not Config.WEKAN_BASE_URL:
            logger.info("Source base URL not configured; skipping sync source=%s", self.source_name)
            AppState.mark_source_ok(self.source_name)
            return

        if not Config.TG_GROUP_CHAT_ID:
            logger.warning("TG_GROUP_CHAT_ID is not set; won't post notifications")
            AppState.mark_source_ok(self.source_name)
            return

        interval = max(10, Config.WEKAN_SYNC_INTERVAL_SEC)
        logger.info("Source sync interval set to %s seconds", interval)

        try:
            while True:
                try:
                    await self._sync_iteration()
                    AppState.mark_source_ok(self.source_name)
                except Exception as e:
                    logger.error("Source sync iteration failed: %s", e)
                    AppState.mark_source_error(self.source_name, str(e))
                await asyncio.sleep(interval)
        finally:
            await self.adapter.client.close()

    async def _sync_iteration(self):
        start_time = datetime.now()
        logger.info("sync start source=%s", self.source_name)
        try:
            tasks = list(await self.adapter.fetch_tasks(scope=None))
            stats = getattr(self.adapter, "last_stats", {})
            logger.info(
                "boards=%s lists=%s cards=%s",
                stats.get("boards", 0),
                stats.get("lists", 0),
                stats.get("cards", len(tasks)),
            )

            await self.task_sync._persist(tasks)
            logger.info("tasks_state upsert ok (%d tasks)", len(tasks))

            if self.telegram_bot is not None:
                remaining = Config.WEKAN_NOTIFY_MAX_PER_TICK
                try:
                    assignments_sent = await notify_new_assignments(
                        self.telegram_bot,
                        self.repo,
                        Config,
                        limit=remaining,
                    )
                except Exception as e:
                    logger.error("assignment notifications failed: %s", e)
                    raise
                remaining -= assignments_sent
                try:
                    due_soon_sent = await notify_due_soon(
                        self.telegram_bot,
                        self.repo,
                        Config,
                        limit=remaining,
                    )
                except Exception as e:
                    logger.error("due-soon notifications failed: %s", e)
                    raise
                remaining -= due_soon_sent
                try:
                    overdue_sent = await notify_overdue(
                        self.telegram_bot,
                        self.repo,
                        Config,
                        limit=remaining,
                    )
                except Exception as e:
                    logger.error("overdue notifications failed: %s", e)
                    raise
                logger.info(
                    "notifications: assignments=%d due_soon=%d overdue=%d",
                    assignments_sent,
                    due_soon_sent,
                    overdue_sent,
                )

            duration = datetime.now() - start_time
            logger.info(f"sync done in {duration.total_seconds():.2f} sec")
        except Exception as e:
            logger.error("Error during sync iteration: %s", e)
            raise
