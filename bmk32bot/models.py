"""
Data models module.

Defines ORM-like data structures for the application.
"""

from dataclasses import dataclass
from datetime import datetime, date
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


@dataclass
class WekanCardState:
    """Wekan card state model."""

    wekan_card_id: str
    board_id: str
    list_id: str
    title: str
    due_at: Optional[datetime] = None
    assignee_ids: Optional[str] = None  # JSON array of assignee IDs
    updated_at: Optional[datetime] = None
    first_seen_at: Optional[datetime] = None
    last_seen_at: Optional[datetime] = None
    notified_assignee: bool = False
    notified_due_24h: bool = False
    notified_overdue: Optional[date] = None
    board_title: Optional[str] = None
    list_title: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'wekan_card_id': self.wekan_card_id,
            'board_id': self.board_id,
            'list_id': self.list_id,
            'title': self.title,
            'due_at': self.due_at,
            'assignee_ids': self.assignee_ids,
            'updated_at': self.updated_at,
            'first_seen_at': self.first_seen_at,
            'last_seen_at': self.last_seen_at,
            'notified_assignee': self.notified_assignee,
            'notified_due_24h': self.notified_due_24h,
            'notified_overdue': self.notified_overdue,
            'board_title': self.board_title,
            'list_title': self.list_title,
        }


@dataclass
class UserIdentity:
    """User identity mapping model."""

    id: Optional[int] = None
    sink: str = 'telegram'
    sink_user_id: int = 0
    sink_username: Optional[str] = None
    email: Optional[str] = None
    source: Optional[str] = None
    source_user_id: Optional[str] = None
    source_username: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'sink': self.sink,
            'sink_user_id': self.sink_user_id,
            'sink_username': self.sink_username,
            'email': self.email,
            'source': self.source,
            'source_user_id': self.source_user_id,
            'source_username': self.source_username,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }
