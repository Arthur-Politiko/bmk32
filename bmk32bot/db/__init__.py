"""
Database module.

Provides connection pool and utility functions for database operations.
"""

import asyncpg
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

logger = logging.getLogger(__name__)


class Database:
    """Database connection handler."""

    _pool = None

    @classmethod
    async def initialize(cls, host: str, database: str, user: str, password: str):
        """Initialize connection pool."""
        cls._pool = await asyncpg.create_pool(
            host=host,
            database=database,
            user=user,
            password=password,
            min_size=5,
            max_size=20
        )
        logger.info("Database connection pool initialized")

    @classmethod
    async def get_connection(cls):
        """Get a connection from the pool."""
        if cls._pool is None:
            raise RuntimeError("Database not initialized")
        return await cls._pool.acquire()

    @classmethod
    async def release_connection(cls, conn):
        """Release a previously acquired connection back to the pool."""
        if cls._pool is None:
            raise RuntimeError("Database not initialized")
        await cls._pool.release(conn)

    @classmethod
    async def execute(cls, query: str, *args):
        """Execute a query with automatic connection management."""
        conn = await cls.get_connection()
        try:
            return await conn.execute(query, *args)
        finally:
            await cls.release_connection(conn)

    @classmethod
    async def fetch(cls, query: str, *args):
        """Fetch results with automatic connection management."""
        conn = await cls.get_connection()
        try:
            return await conn.fetch(query, *args)
        finally:
            await cls.release_connection(conn)

    @classmethod
    async def fetchrow(cls, query: str, *args):
        """Fetch a single row with automatic connection management."""
        conn = await cls.get_connection()
        try:
            return await conn.fetchrow(query, *args)
        finally:
            await cls.release_connection(conn)


async def get_db():
    """Dependency: Get database connection."""
    conn = await Database.get_connection()
    try:
        yield conn
    finally:
        await Database.release_connection(conn)


async def get_brief_data(deadline_ignore_days: int = 90) -> Dict[str, Any]:
    """Get aggregated data for /brief command from database."""
    # Calculate the cutoff date for "garbage" deadlines
    cutoff_date = datetime.now() + timedelta(days=deadline_ignore_days)
    
    query = """
        SELECT
            COUNT(*) FILTER (WHERE due_at < NOW() AND due_at > NOW() - INTERVAL '90 days') as overdue,
            COUNT(*) FILTER (WHERE due_at >= NOW() AND due_at <= NOW() + INTERVAL '24 hours' AND due_at < $1) as due_soon,
            COUNT(*) FILTER (WHERE due_at IS NULL OR due_at >= $1) as no_deadline
        FROM wekan_cards_state
        WHERE last_seen_at IS NOT NULL
    """
    
    row = await Database.fetchrow(query, cutoff_date)
    
    return {
        'overdue': row['overdue'] if row['overdue'] else 0,
        'due_soon': row['due_soon'] if row['due_soon'] else 0,
        'no_deadline': row['no_deadline'] if row['no_deadline'] else 0
    }


async def fetch_brief_overdue(
    limit: int,
    exclude_lists,
    ignore_after_days: int,
    lookback_days: int,
):
    query = """
        SELECT title, board_title, list_title, due_at, assignee_ids, wekan_card_id
        FROM wekan_cards_state
        WHERE due_at IS NOT NULL
          AND due_at < NOW()
          AND due_at >= NOW() - make_interval(days => $3)
          AND due_at <= NOW() + make_interval(days => $2)
          AND (list_title IS NULL OR list_title <> ALL($4::text[]))
        ORDER BY due_at ASC
        LIMIT $1
    """
    return await Database.fetch(query, limit, ignore_after_days, lookback_days, list(exclude_lists))


async def fetch_brief_due_soon(
    limit: int,
    exclude_lists,
    ignore_after_days: int,
    warn_hours: int,
):
    query = """
        SELECT title, board_title, list_title, due_at, assignee_ids, wekan_card_id
        FROM wekan_cards_state
        WHERE due_at IS NOT NULL
          AND due_at > NOW()
          AND due_at <= NOW() + make_interval(hours => $3)
          AND due_at <= NOW() + make_interval(days => $2)
          AND (list_title IS NULL OR list_title <> ALL($4::text[]))
        ORDER BY due_at ASC
        LIMIT $1
    """
    return await Database.fetch(query, limit, ignore_after_days, warn_hours, list(exclude_lists))


async def fetch_brief_no_deadline(
    limit: int,
    exclude_lists,
    ignore_after_days: int,
):
    query = """
        SELECT title, board_title, list_title, due_at, assignee_ids, wekan_card_id
        FROM wekan_cards_state
        WHERE (due_at IS NULL OR due_at > NOW() + make_interval(days => $2))
          AND (list_title IS NULL OR list_title <> ALL($3::text[]))
        ORDER BY last_seen_at DESC
        LIMIT $1
    """
    return await Database.fetch(query, limit, ignore_after_days, list(exclude_lists))
