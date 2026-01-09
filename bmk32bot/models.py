"""
Data models module.

Defines ORM-like data structures for the application.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Task:
    """Task model."""

    id: Optional[int] = None
    chat_id: int = 0
    title: str = ""
    assignee: Optional[str] = None
    deadline: Optional[str] = None
    status: str = "awaiting_confirmation"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'chat_id': self.chat_id,
            'title': self.title,
            'assignee': self.assignee,
            'deadline': self.deadline,
            'status': self.status,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }


@dataclass
class Message:
    """Message model."""

    id: Optional[int] = None
    telegram_message_id: int = 0
    chat_id: int = 0
    text: Optional[str] = None
    user_id: int = 0
    ts: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'telegram_message_id': self.telegram_message_id,
            'chat_id': self.chat_id,
            'text': self.text,
            'user_id': self.user_id,
            'ts': self.ts,
        }
