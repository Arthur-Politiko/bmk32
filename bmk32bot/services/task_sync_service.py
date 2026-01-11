"""
Universal task sync service.

Coordinates adapters and repositories without source-specific logic.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Iterable

from db.task_repo import TaskRepo
from sources.base import SourceTask, TaskSourceAdapter


class TaskSyncService:
    """Syncs tasks from a source adapter into tasks_state."""

    def __init__(self, adapter: TaskSourceAdapter, repo: TaskRepo):
        self.adapter = adapter
        self.repo = repo

    async def sync_snapshot(self, scope=None) -> int:
        tasks = await self.adapter.fetch_tasks(scope)
        return await self._persist(tasks)

    async def sync_updates(self, scope=None, cursor=None) -> int:
        tasks, _ = await self.adapter.fetch_task_changes(scope, cursor)
        return await self._persist(tasks)

    async def _persist(self, tasks: Iterable[SourceTask]) -> int:
        rows = []
        for task in tasks:
            last_seen_at = task.source_updated_at or datetime.now()
            assignee_ids = (
                json.dumps(task.assignee_ids)
                if task.assignee_ids is not None
                else None
            )
            assignee_names = (
                json.dumps(task.assignee_names)
                if task.assignee_names is not None
                else None
            )
            labels = json.dumps(task.labels) if task.labels is not None else None
            rows.append(
                (
                    task.source,
                    task.source_task_id,
                    task.source_updated_at,
                    task.project_id,
                    task.project_name,
                    task.container_id,
                    task.container_name,
                    task.status_category,
                    task.title,
                    task.description,
                    task.url,
                    assignee_ids,
                    assignee_names,
                    task.due_at,
                    labels,
                    task.priority,
                    last_seen_at,
                )
            )
        return await self.repo.upsert_tasks(rows)
