"""
Task repository for tasks_state.

Provides universal access to task snapshots regardless of source.
"""
import logging
from typing import Iterable, Sequence

from db import Database

logger = logging.getLogger(__name__)


class TaskRepo:
    """Repository for tasks_state with optional source scoping."""

    def __init__(self, db=Database, source: str = "wekan"):
        self.db = db
        self.source = source

    async def upsert_tasks(self, rows: Sequence[tuple]) -> int:
        """Upsert tasks_state rows. Returns number of rows processed."""
        if not rows:
            return 0
        query = """
            INSERT INTO tasks_state (
                source,
                source_task_id,
                source_updated_at,
                project_id,
                project_name,
                container_id,
                container_name,
                status_category,
                title,
                description,
                url,
                assignee_ids,
                assignee_names,
                due_at,
                labels,
                priority,
                first_seen_at,
                last_seen_at
            )
            VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8,
                $9, $10, $11, $12, $13, $14, $15, $16,
                NOW(), $17
            )
            ON CONFLICT (source, source_task_id)
            DO UPDATE SET
                source_updated_at = EXCLUDED.source_updated_at,
                project_id = EXCLUDED.project_id,
                project_name = EXCLUDED.project_name,
                container_id = EXCLUDED.container_id,
                container_name = EXCLUDED.container_name,
                status_category = EXCLUDED.status_category,
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                url = EXCLUDED.url,
                assignee_ids = EXCLUDED.assignee_ids,
                assignee_names = EXCLUDED.assignee_names,
                due_at = EXCLUDED.due_at,
                labels = EXCLUDED.labels,
                priority = EXCLUDED.priority,
                last_seen_at = EXCLUDED.last_seen_at
        """
        conn = await self.db.get_connection()
        try:
            await conn.executemany(query, rows)
            return len(rows)
        finally:
            await self.db.release_connection(conn)

    async def fetch_assignment_candidates(
        self,
        limit: int,
        exclude_containers: Sequence[str],
    ):
        query = """
            SELECT source_task_id, project_name, container_name, title, due_at, assignee_ids, url
            FROM tasks_state
            WHERE source = $2
              AND assignee_ids IS NOT NULL
              AND assignee_ids <> '[]'::jsonb
              AND notified_assignee = FALSE
              AND (container_name IS NULL OR container_name <> ALL($3::text[]))
            ORDER BY last_seen_at ASC
            LIMIT $1
        """
        return await self.db.fetch(query, limit, self.source, list(exclude_containers))

    async def fetch_due_soon_candidates(
        self,
        limit: int,
        warn_hours: int,
        ignore_after_days: int,
        exclude_containers: Sequence[str],
    ):
        query = """
            SELECT source_task_id, project_name, container_name, title, due_at, url
            FROM tasks_state
            WHERE source = $2
              AND due_at IS NOT NULL
              AND due_at > NOW()
              AND due_at <= NOW() + make_interval(hours => $3)
              AND due_at <= NOW() + make_interval(days => $4)
              AND notified_due_24h = FALSE
              AND (container_name IS NULL OR container_name <> ALL($5::text[]))
            ORDER BY due_at ASC
            LIMIT $1
        """
        return await self.db.fetch(
            query,
            limit,
            self.source,
            warn_hours,
            ignore_after_days,
            list(exclude_containers),
        )

    async def fetch_overdue_candidates(
        self,
        limit: int,
        lookback_days: int,
        ignore_after_days: int,
        exclude_containers: Sequence[str],
    ):
        query = """
            SELECT source_task_id, project_name, container_name, title, due_at, url
            FROM tasks_state
            WHERE source = $2
              AND due_at IS NOT NULL
              AND due_at < NOW()
              AND due_at >= NOW() - make_interval(days => $3)
              AND due_at <= NOW() + make_interval(days => $4)
              AND (notified_overdue IS NULL OR notified_overdue <> CURRENT_DATE)
              AND (container_name IS NULL OR container_name <> ALL($5::text[]))
            ORDER BY due_at ASC
            LIMIT $1
        """
        return await self.db.fetch(
            query,
            limit,
            self.source,
            lookback_days,
            ignore_after_days,
            list(exclude_containers),
        )

    async def mark_assignee_notified(self, task_ids: Iterable[str]) -> int:
        if not task_ids:
            return 0
        query = """
            UPDATE tasks_state
            SET notified_assignee = TRUE
            WHERE source = $2
              AND source_task_id = ANY($1::text[])
        """
        return await self.db.execute(query, list(task_ids), self.source)

    async def mark_due_24h_notified(self, task_ids: Iterable[str]) -> int:
        if not task_ids:
            return 0
        query = """
            UPDATE tasks_state
            SET notified_due_24h = TRUE
            WHERE source = $2
              AND source_task_id = ANY($1::text[])
        """
        return await self.db.execute(query, list(task_ids), self.source)

    async def mark_overdue_notified(self, task_ids: Iterable[str]) -> int:
        if not task_ids:
            return 0
        query = """
            UPDATE tasks_state
            SET notified_overdue = CURRENT_DATE
            WHERE source = $2
              AND source_task_id = ANY($1::text[])
        """
        return await self.db.execute(query, list(task_ids), self.source)

    async def get_brief_totals(
        self,
        ignore_after_days: int,
        warn_hours: int,
        lookback_days: int,
    ):
        query = """
            SELECT
                COUNT(*) FILTER (
                    WHERE due_at < NOW()
                      AND due_at > NOW() - make_interval(days => $4)
                ) as overdue,
                COUNT(*) FILTER (
                    WHERE due_at >= NOW()
                      AND due_at <= NOW() + make_interval(hours => $3)
                      AND due_at <= NOW() + make_interval(days => $2)
                ) as due_soon,
                COUNT(*) FILTER (
                    WHERE due_at IS NULL
                       OR due_at > NOW() + make_interval(days => $2)
                ) as no_deadline
            FROM tasks_state
            WHERE source = $1
        """
        row = await self.db.fetchrow(
            query,
            self.source,
            ignore_after_days,
            warn_hours,
            lookback_days,
        )
        return {
            'overdue': row['overdue'] if row and row['overdue'] else 0,
            'due_soon': row['due_soon'] if row and row['due_soon'] else 0,
            'no_deadline': row['no_deadline'] if row and row['no_deadline'] else 0,
        }

    async def fetch_brief_overdue(
        self,
        limit: int,
        exclude_containers: Sequence[str],
        ignore_after_days: int,
        lookback_days: int,
    ):
        query = """
            SELECT title, project_name, container_name, due_at, assignee_ids, source_task_id
            FROM tasks_state
            WHERE source = $2
              AND due_at IS NOT NULL
              AND due_at < NOW()
              AND due_at >= NOW() - make_interval(days => $4)
              AND due_at <= NOW() + make_interval(days => $3)
              AND (container_name IS NULL OR container_name <> ALL($5::text[]))
            ORDER BY due_at ASC
            LIMIT $1
        """
        return await self.db.fetch(
            query,
            limit,
            self.source,
            ignore_after_days,
            lookback_days,
            list(exclude_containers),
        )

    async def fetch_brief_due_soon(
        self,
        limit: int,
        exclude_containers: Sequence[str],
        ignore_after_days: int,
        warn_hours: int,
    ):
        query = """
            SELECT title, project_name, container_name, due_at, assignee_ids, source_task_id
            FROM tasks_state
            WHERE source = $2
              AND due_at IS NOT NULL
              AND due_at > NOW()
              AND due_at <= NOW() + make_interval(hours => $4)
              AND due_at <= NOW() + make_interval(days => $3)
              AND (container_name IS NULL OR container_name <> ALL($5::text[]))
            ORDER BY due_at ASC
            LIMIT $1
        """
        return await self.db.fetch(
            query,
            limit,
            self.source,
            ignore_after_days,
            warn_hours,
            list(exclude_containers),
        )

    async def fetch_brief_no_deadline(
        self,
        limit: int,
        exclude_containers: Sequence[str],
        ignore_after_days: int,
    ):
        query = """
            SELECT title, project_name, container_name, due_at, assignee_ids, source_task_id
            FROM tasks_state
            WHERE source = $2
              AND (due_at IS NULL OR due_at > NOW() + make_interval(days => $3))
              AND (container_name IS NULL OR container_name <> ALL($4::text[]))
            ORDER BY last_seen_at DESC
            LIMIT $1
        """
        return await self.db.fetch(
            query,
            limit,
            self.source,
            ignore_after_days,
            list(exclude_containers),
        )
