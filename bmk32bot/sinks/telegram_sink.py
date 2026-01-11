"""
Telegram sink (stub).
"""
from __future__ import annotations

from sinks.base import NotificationSink


class TelegramSink(NotificationSink):
    """Telegram notification sink placeholder."""

    async def send_assignment(self, text: str) -> None:
        return None

    async def send_due_soon(self, text: str) -> None:
        return None

    async def send_overdue(self, text: str) -> None:
        return None

    async def send_brief(self, text: str) -> None:
        return None
