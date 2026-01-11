"""
Task brief service.

Provides functionality to compose brief text summaries of tasks from database.
"""
import logging
from datetime import datetime

from config import Config
from db.task_repo import TaskRepo

logger = logging.getLogger(__name__)


async def compose_brief_text() -> str:
    """Compose a brief text summary of tasks from database."""
    try:
        repo = TaskRepo()

        totals = await repo.get_brief_totals(
            Config.DEADLINE_IGNORE_AFTER_DAYS,
            Config.DEADLINE_WARN_HOURS,
            Config.OVERDUE_NOTIFY_LOOKBACK_DAYS,
        )
        overdue_count = totals.get('overdue', 0)
        due_soon_count = totals.get('due_soon', 0)
        no_deadline_count = totals.get('no_deadline', 0)

        limit = Config.BRIEF_LIMIT_PER_SECTION
        overdue_cards = await repo.fetch_brief_overdue(
            limit,
            Config.WEKAN_EXCLUDE_LIST_TITLES,
            Config.DEADLINE_IGNORE_AFTER_DAYS,
            Config.OVERDUE_NOTIFY_LOOKBACK_DAYS,
        )
        due_soon_cards = await repo.fetch_brief_due_soon(
            limit,
            Config.WEKAN_EXCLUDE_LIST_TITLES,
            Config.DEADLINE_IGNORE_AFTER_DAYS,
            Config.DEADLINE_WARN_HOURS,
        )
        no_deadline_cards = await repo.fetch_brief_no_deadline(
            limit,
            Config.WEKAN_EXCLUDE_LIST_TITLES,
            Config.DEADLINE_IGNORE_AFTER_DAYS,
        )

        parts = []
        parts.append(f"⛔ Просрочено: {overdue_count}")
        parts.extend(_format_brief_cards(overdue_cards))
        parts.append("")
        parts.append(f"⏰ В ближайшие 24ч: {due_soon_count}")
        parts.extend(_format_brief_cards(due_soon_cards))
        parts.append("")
        parts.append(f"🧊 Без срока: {no_deadline_count}")
        parts.extend(_format_brief_cards(no_deadline_cards, show_due=False))

        return "\n".join(parts).strip()
    except Exception as e:
        logger.error(f"Error composing brief text from database: {e}")
        return f"❌ Ошибка при формировании сводки задач: {e}"


def _format_brief_cards(cards, show_due: bool = True) -> list[str]:
    if not cards:
        return ["— нет задач"]

    lines = []
    for row in cards:
        row_dict = dict(row)
        title = row_dict.get('title') or '<без названия>'
        project_name = row_dict.get('project_name') or ''
        container_name = row_dict.get('container_name') or ''
        location = "/".join(filter(None, [project_name, container_name]))
        due_at = row_dict.get('due_at')
        if show_due and isinstance(due_at, datetime):
            due_str = due_at.strftime('%Y-%m-%d %H:%M')
            lines.append(f"• {title} — {location} — срок {due_str}")
        else:
            lines.append(f"• {title} — {location}")
    return lines
