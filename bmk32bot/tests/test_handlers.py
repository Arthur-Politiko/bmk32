"""Pytest coverage for command handlers."""

import os
import sys
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from handlers.commands import status_handler, reset_db_handler
from app_state import AppState, ComponentStatus
from config import Config


class MockMessage:
    def __init__(self, user_id: int = 12345):
        self.from_user = SimpleNamespace(id=user_id)
        self.chat = SimpleNamespace(id=user_id)
        self.text = ""
        self.answer = AsyncMock()


@pytest.mark.asyncio
async def test_status_handler_reports_status():
    AppState.app_start_time = datetime.now() - timedelta(seconds=65)
    AppState.db_status = ComponentStatus.OK
    AppState.db_error = ""
    AppState.db_connection_attempts = 1
    AppState.logging_status = ComponentStatus.OK
    AppState.logging_error = ""
    AppState.mark_source_ok("wekan")
    Config.CHAT_ENABLED = True
    Config.LLM_API_KEY = "test-key"

    message = MockMessage()
    await status_handler(message)

    message.answer.assert_called_once()
    sent_text = message.answer.call_args.args[0]
    assert "Статус приложения" in sent_text
    assert "БД" in sent_text
    assert "Все системы функционируют нормально" in sent_text


@pytest.mark.asyncio
async def test_reset_db_handler_resets_state():
    AppState.db_status = ComponentStatus.ERROR
    AppState.db_error = "boom"
    AppState.db_connection_attempts = 3

    message = MockMessage()
    await reset_db_handler(message)

    assert AppState.db_status == ComponentStatus.OK
    assert AppState.db_error == ""
    assert AppState.db_connection_attempts == 0
    message.answer.assert_called_once()
