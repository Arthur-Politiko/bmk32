"""
Notification sink interface.

Defines how notifications are delivered to an external channel.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class NotificationSink(ABC):
    """Base interface for notification sinks."""

    @abstractmethod
    async def send_assignment(self, text: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def send_due_soon(self, text: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def send_overdue(self, text: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def send_brief(self, text: str) -> None:
        raise NotImplementedError
