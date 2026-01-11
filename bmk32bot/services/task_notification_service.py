"""
Task notification service.

Orchestrates assignment/due/overdue notifications based on tasks_state.
"""
import logging
from datetime import datetime
from typing import Optional, Sequence

from aiogram import Bot

from config import Config
from db.task_repo import TaskRepo

logger = logging.getLogger(__name__)


def _parse_chat_id(raw_chat_id: str):
    """Return chat id as int when possible for aiogram compatibility."""
    try:
        return int(raw_chat_id)
    except (TypeError, ValueError):
        return raw_chat_id


def _format_due_text(due_at) -> str:
    if isinstance(due_at, datetime):
        return due_at.strftime('%Y-%m-%d %H:%M')
    return "нет"


def _format_location(row: dict) -> str:
    project_name = row.get('project_name') or row.get('project_id', '')
    container_name = row.get('container_name') or row.get('container_id', '')
    return " / ".join(filter(None, [project_name, container_name]))


def _format_card_ref(row: dict) -> str:
    return row.get('url') or row.get('source_task_id') or ''


def _format_assignment_message(row: dict) -> str:
    """Compose a notification message for a newly assigned task."""
    title = row.get('title') or '<untitled>'
    due_text = _format_due_text(row.get('due_at'))
    location = _format_location(row)
    card_ref = _format_card_ref(row)

    return (
        f"📌 Назначена задача: {title}\n"
        f"Проект: {location}\n"
        f"Дедлайн: {due_text}\n"
        f"Задача: {card_ref}"
    )


def _format_due_soon_message(row: dict) -> str:
    title = row.get('title') or '<untitled>'
    due_text = _format_due_text(row.get('due_at'))
    location = _format_location(row)
    card_ref = _format_card_ref(row)
    return (
        f"⏰ Скоро дедлайн: {title}\n"
        f"Проект: {location}\n"
        f"Дедлайн: {due_text}\n"
        f"Задача: {card_ref}"
    )


def _format_overdue_message(row: dict) -> str:
    title = row.get('title') or '<untitled>'
    due_text = _format_due_text(row.get('due_at'))
    location = _format_location(row)
    card_ref = _format_card_ref(row)
    return (
        f"⛔ Просрочено: {title}\n"
        f"Проект: {location}\n"
        f"Дедлайн: {due_text}\n"
        f"Задача: {card_ref}"
    )


async def notify_new_assignments(
    bot: Optional[Bot],
    db_repo: Optional[TaskRepo] = None,
    config=Config,
    limit: Optional[int] = None,
) -> int:
    """Send notifications for newly assigned tasks and mark them as notified."""
    if bot is None:
        return 0

    if not config.WEKAN_NOTIFY_ASSIGNMENTS:
        logger.debug("Assignment notifications are disabled")
        return 0

    if not config.TG_GROUP_CHAT_ID:
        logger.warning("TG_GROUP_CHAT_ID is not set; skipping assignment notifications")
        return 0

    repo = db_repo or TaskRepo()
    logger.debug(
        "assignment notify start source=%s limit=%s exclude=%s chat_id=%s",
        repo.source,
        limit if limit is not None else config.WEKAN_NOTIFY_MAX_PER_TICK,
        list(config.WEKAN_EXCLUDE_LIST_TITLES),
        config.TG_GROUP_CHAT_ID,
    )
    if limit is None:
        limit = config.WEKAN_NOTIFY_MAX_PER_TICK
    limit = max(1, limit)
    rows = await repo.fetch_assignment_candidates(
        limit,
        config.WEKAN_EXCLUDE_LIST_TITLES,
    )
    if not rows:
        logger.debug("No assignment candidates found")
        return 0

    chat_id = _parse_chat_id(config.TG_GROUP_CHAT_ID)
    notified_ids = []
    for row in rows:
        row_dict = dict(row)
        message = _format_assignment_message(row_dict)
        logger.debug(
            "assignment notify task_id=%s title=%s",
            row_dict.get('source_task_id'),
            row_dict.get('title'),
        )
        try:
            await bot.send_message(chat_id=chat_id, text=message)
        except Exception as e:
            logger.error("assignment notify failed task_id=%s error=%s", row_dict.get('source_task_id'), e)
            raise
        notified_ids.append(row_dict.get('source_task_id'))

    await repo.mark_assignee_notified(notified_ids)
    return len(notified_ids)


async def notify_due_soon(
    bot: Optional[Bot],
    db_repo: Optional[TaskRepo] = None,
    config=Config,
    limit: Optional[int] = None,
) -> int:
    if bot is None:
        return 0

    if not config.TG_GROUP_CHAT_ID:
        logger.warning("TG_GROUP_CHAT_ID is not set; skipping due-soon notifications")
        return 0

    repo = db_repo or TaskRepo()
    logger.debug(
        "due-soon notify start source=%s limit=%s exclude=%s chat_id=%s",
        repo.source,
        limit if limit is not None else config.WEKAN_NOTIFY_MAX_PER_TICK,
        list(config.WEKAN_EXCLUDE_LIST_TITLES),
        config.TG_GROUP_CHAT_ID,
    )
    if limit is None:
        limit = config.WEKAN_NOTIFY_MAX_PER_TICK
    if limit <= 0:
        return 0

    rows = await repo.fetch_due_soon_candidates(
        limit,
        config.DEADLINE_WARN_HOURS,
        config.DEADLINE_IGNORE_AFTER_DAYS,
        config.WEKAN_EXCLUDE_LIST_TITLES,
    )
    if not rows:
        return 0

    chat_id = _parse_chat_id(config.TG_GROUP_CHAT_ID)
    notified_ids = []
    for row in rows:
        row_dict = dict(row)
        try:
            await bot.send_message(chat_id=chat_id, text=_format_due_soon_message(row_dict))
        except Exception as e:
            logger.error("due-soon notify failed task_id=%s error=%s", row_dict.get('source_task_id'), e)
            raise
        notified_ids.append(row_dict.get('source_task_id'))

    await repo.mark_due_24h_notified(notified_ids)
    return len(notified_ids)


async def notify_overdue(
    bot: Optional[Bot],
    db_repo: Optional[TaskRepo] = None,
    config=Config,
    limit: Optional[int] = None,
) -> int:
    if bot is None:
        return 0

    if not config.TG_GROUP_CHAT_ID:
        logger.warning("TG_GROUP_CHAT_ID is not set; skipping overdue notifications")
        return 0

    repo = db_repo or TaskRepo()
    logger.debug(
        "overdue notify start source=%s limit=%s exclude=%s chat_id=%s",
        repo.source,
        limit if limit is not None else config.WEKAN_NOTIFY_MAX_PER_TICK,
        list(config.WEKAN_EXCLUDE_LIST_TITLES),
        config.TG_GROUP_CHAT_ID,
    )
    if limit is None:
        limit = config.WEKAN_NOTIFY_MAX_PER_TICK
    if limit <= 0:
        return 0

    rows = await repo.fetch_overdue_candidates(
        limit,
        config.OVERDUE_NOTIFY_LOOKBACK_DAYS,
        config.DEADLINE_IGNORE_AFTER_DAYS,
        config.WEKAN_EXCLUDE_LIST_TITLES,
    )
    if not rows:
        return 0

    chat_id = _parse_chat_id(config.TG_GROUP_CHAT_ID)
    notified_ids = []
    for row in rows:
        row_dict = dict(row)
        try:
            await bot.send_message(chat_id=chat_id, text=_format_overdue_message(row_dict))
        except Exception as e:
            logger.error("overdue notify failed task_id=%s error=%s", row_dict.get('source_task_id'), e)
            raise
        notified_ids.append(row_dict.get('source_task_id'))

    await repo.mark_overdue_notified(notified_ids)
    return len(notified_ids)
