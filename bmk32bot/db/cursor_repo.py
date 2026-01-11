"""
Sync cursor repository.

Stores and retrieves incremental sync cursors.
"""
from __future__ import annotations

from typing import Optional

from db import Database
from sources.base import SyncCursor


class CursorRepo:
    """Repository for sync_cursors table (scope_key like 'board:<id>' or 'project:<key>')."""

    def __init__(self, db=Database, source: str = "wekan"):
        self.db = db
        self.source = source

    async def get_cursor(self, scope_key: str) -> Optional[SyncCursor]:
        query = """
            SELECT source, scope_key, cursor_type, cursor_value, updated_at
            FROM sync_cursors
            WHERE source = $1 AND scope_key = $2
        """
        row = await self.db.fetchrow(query, self.source, scope_key)
        if not row:
            return None
        return SyncCursor(
            source=row["source"],
            scope_key=row["scope_key"],
            cursor_type=row["cursor_type"],
            cursor_value=row["cursor_value"],
            updated_at=row["updated_at"],
        )

    async def upsert_cursor(self, cursor: SyncCursor) -> None:
        query = """
            INSERT INTO sync_cursors (source, scope_key, cursor_type, cursor_value)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (source, scope_key)
            DO UPDATE SET
                cursor_type = EXCLUDED.cursor_type,
                cursor_value = EXCLUDED.cursor_value,
                updated_at = NOW()
        """
        await self.db.execute(
            query,
            cursor.source,
            cursor.scope_key,
            cursor.cursor_type,
            cursor.cursor_value,
        )
