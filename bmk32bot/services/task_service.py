"""
Task service module.

Contains business logic for task management.
"""

import logging
import json
from datetime import datetime
from typing import List, Optional
from models import Task
from db import Database

logger = logging.getLogger(__name__)


class TaskService:
    """Business logic for task operations."""

    def __init__(self):
        """Initialize task service."""
        pass

    async def create_task(self, chat_id: int, message_id: int, title: str, assignee: Optional[str] = None, deadline: Optional[str] = None) -> int:
        """Create a new task."""
        payload = {
            "title": title,
            "assignee": assignee,
            "deadline": deadline
        }
        query = """
            INSERT INTO actions (chat_id, message_id, type, payload_json, status)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id
        """
        # Get a connection from the pool for this operation
        conn = await Database.get_connection()
        try:
            task_id = await conn.fetchval(
                query,
                chat_id,
                message_id,
                'task',
                json.dumps(payload),
                'awaiting_confirmation'
            )
            logger.info(f"Task created: {task_id}")
            return task_id
        finally:
            # Always release the connection back to the pool
            await Database.release_connection(conn)

    async def get_tasks(self, limit: int = 10) -> List[Task]:
        """Fetch recent tasks."""
        query = """
            SELECT id, chat_id, payload_json, status, created_at
            FROM actions
            WHERE type = 'task'
            ORDER BY created_at DESC
            LIMIT $1
        """
        # Get a connection from the pool for this operation
        conn = await Database.get_connection()
        try:
            rows = await conn.fetch(query, limit)
            tasks = []
            for row in rows:
                payload = json.loads(row['payload_json']) if row['payload_json'] else {}
                task = Task(
                    id=row['id'],
                    chat_id=row['chat_id'],
                    title=payload.get('title', ''),
                    assignee=payload.get('assignee'),
                    deadline=payload.get('deadline'),
                    status=row['status'],
                    created_at=row['created_at']
                )
                tasks.append(task)
            return tasks
        finally:
            # Always release the connection back to the pool
            await Database.release_connection(conn)

    async def update_task_status(self, task_id: int, status: str) -> bool:
        """Update task status."""
        query = "UPDATE actions SET status = $1, updated_at = $2 WHERE id = $3"
        # Get a connection from the pool for this operation
        conn = await Database.get_connection()
        try:
            result = await conn.execute(query, status, datetime.now(), task_id)
            return result == "UPDATE 1"
        finally:
            # Always release the connection back to the pool
            await Database.release_connection(conn)
