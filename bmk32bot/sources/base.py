"""
Source adapter interface.

Defines how tasks are fetched from an external system.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional, Tuple


@dataclass(frozen=True)
class SourceTask:
    """Canonical task snapshot produced by source adapters."""
    source: str
    source_task_id: str
    source_updated_at: datetime
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    container_id: Optional[str] = None
    container_name: Optional[str] = None
    status_category: str = "unknown"
    title: str = ""
    description: Optional[str] = None
    url: Optional[str] = None
    assignee_ids: Optional[list[str]] = None
    assignee_names: Optional[list[str]] = None
    due_at: Optional[datetime] = None
    labels: Optional[list[str]] = None
    priority: Optional[str] = None
    extra: Optional[dict] = None


@dataclass(frozen=True)
class SyncCursor:
    """Cursor for incremental sync tracking (e.g., scope_key='board:<id>')."""
    source: str
    scope_key: str
    cursor_type: str
    cursor_value: str
    updated_at: Optional[datetime] = None


class TaskSourceAdapter(ABC):
    """Base interface for task sources (Wekan/Jira/...)."""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Canonical source name (e.g., 'wekan', 'jira')."""
        raise NotImplementedError

    @abstractmethod
    async def connect(self) -> None:
        """Ensure adapter can connect/authenticate."""
        raise NotImplementedError

    @abstractmethod
    async def healthcheck(self) -> bool:
        """Return True when source is reachable."""
        raise NotImplementedError

    @property
    @abstractmethod
    def capabilities(self) -> set[str]:
        """Capabilities like {'read', 'webhooks', 'write'}."""
        raise NotImplementedError

    @abstractmethod
    async def fetch_tasks(self, scope: Optional[dict]) -> Iterable[SourceTask]:
        """Return a full snapshot of tasks for this scope."""
        raise NotImplementedError

    @abstractmethod
    async def fetch_task_changes(
        self,
        scope: Optional[dict],
        cursor: Optional[SyncCursor],
    ) -> Tuple[Iterable[SourceTask], Optional[SyncCursor]]:
        """Return incremental updates when supported plus a new cursor."""
        raise NotImplementedError
