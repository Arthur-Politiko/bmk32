"""
Database module.

Provides connection pool and utility functions for database operations.
"""

import asyncpg
import logging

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
    async def close(cls):
        """Close all connections in the pool."""
        if cls._pool:
            await cls._pool.close()
            logger.info("Database connection pool closed")


async def get_db():
    """Dependency: Get database connection."""
    conn = await Database.get_connection()
    try:
        yield conn
    finally:
        await Database.get_connection().release()
