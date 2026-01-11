"""Pytest coverage for start_periodic_sync entrypoint."""

import os
import sys
from unittest.mock import AsyncMock, patch, ANY

import pytest

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from services.source_sync_runner import start_periodic_sync
from app_state import AppState, ComponentStatus


class DummyBot:
    async def send_message(self, chat_id, text):
        return None


@pytest.mark.asyncio
async def test_start_periodic_sync_skips_without_base_url():
    AppState.sources_status = {}

    with patch('services.source_sync_runner.Config') as mock_config:
        mock_config.WEKAN_BASE_URL = ''
        mock_config.TG_GROUP_CHAT_ID = '123'
        mock_config.SOURCE_NAMES = ['wekan']
        await start_periodic_sync(DummyBot())

    assert AppState.sources_status.get('wekan') == ComponentStatus.OK


@pytest.mark.asyncio
async def test_start_periodic_sync_runs_loop():
    with patch('services.source_sync_runner.Config') as mock_config, \
         patch('services.source_sync_runner.SourceSyncService') as mock_service:
        mock_config.WEKAN_BASE_URL = 'http://wekan:8080'
        mock_config.TG_GROUP_CHAT_ID = '123'
        mock_config.SOURCE_NAMES = ['wekan']
        mock_service.return_value.sync_loop = AsyncMock()

        await start_periodic_sync(DummyBot())

        mock_service.assert_called_once_with(source_name='wekan', telegram_bot=ANY)
        mock_service.return_value.sync_loop.assert_awaited_once()
