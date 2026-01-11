"""
Unit tests for the application.
"""

import os
import sys
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from services.task_brief_service import compose_brief_text

@pytest.mark.asyncio
async def test_compose_brief_text_empty():
    """Test compose_brief_text with empty database."""
    with patch('services.task_brief_service.Config') as mock_config, \
         patch('services.task_brief_service.TaskRepo') as mock_repo_cls:
        mock_repo = mock_repo_cls.return_value
        mock_repo.get_brief_totals = AsyncMock()
        mock_repo.fetch_brief_overdue = AsyncMock()
        mock_repo.fetch_brief_due_soon = AsyncMock()
        mock_repo.fetch_brief_no_deadline = AsyncMock()
        
        # Mock config
        mock_config.DEADLINE_IGNORE_AFTER_DAYS = 90
        mock_config.DEADLINE_WARN_HOURS = 24
        mock_config.OVERDUE_NOTIFY_LOOKBACK_DAYS = 90
        mock_config.BRIEF_LIMIT_PER_SECTION = 5
        mock_config.WEKAN_EXCLUDE_LIST_TITLES = ['Done']

        mock_repo.get_brief_totals.return_value = {'overdue': 0, 'due_soon': 0, 'no_deadline': 0}
        mock_repo.fetch_brief_overdue.return_value = []
        mock_repo.fetch_brief_due_soon.return_value = []
        mock_repo.fetch_brief_no_deadline.return_value = []
        
        result = await compose_brief_text()
        
        assert "Просрочено" in result
        assert "В ближайшие 24ч" in result
        assert "Без срока" in result

@pytest.mark.asyncio
async def test_compose_brief_text_with_cards():
    """Test compose_brief_text with sample cards."""
    with patch('services.task_brief_service.Config') as mock_config, \
         patch('services.task_brief_service.TaskRepo') as mock_repo_cls:
        mock_repo = mock_repo_cls.return_value
        mock_repo.get_brief_totals = AsyncMock()
        mock_repo.fetch_brief_overdue = AsyncMock()
        mock_repo.fetch_brief_due_soon = AsyncMock()
        mock_repo.fetch_brief_no_deadline = AsyncMock()
        
        # Mock config
        mock_config.DEADLINE_IGNORE_AFTER_DAYS = 90
        mock_config.DEADLINE_WARN_HOURS = 24
        mock_config.OVERDUE_NOTIFY_LOOKBACK_DAYS = 90
        mock_config.BRIEF_LIMIT_PER_SECTION = 5
        mock_config.WEKAN_EXCLUDE_LIST_TITLES = ['Done']
        
        # Mock sample data
        overdue_rows = [
            {
                'source_task_id': 'card1',
                'title': 'Test Card 1',
                'project_name': 'Test Board',
                'container_name': 'Test List',
                'due_at': datetime.now() - timedelta(days=1),
                'assignee_ids': None,
            },
        ]
        due_soon_rows = [
            {
                'title': 'Test Card 2',
                'project_name': 'Test Board',
                'container_name': 'Test List 2',
                'due_at': datetime.now() + timedelta(hours=2),
                'assignee_ids': ['user1'],
                'source_task_id': 'card2',
            }
        ]
        no_deadline_rows = [
            {
                'title': 'Test Card 3',
                'project_name': 'Test Board',
                'container_name': 'Test List 3',
                'due_at': None,
                'assignee_ids': None,
                'source_task_id': 'card3',
            }
        ]
        mock_repo.get_brief_totals.return_value = {'overdue': 1, 'due_soon': 1, 'no_deadline': 1}
        mock_repo.fetch_brief_overdue.return_value = overdue_rows
        mock_repo.fetch_brief_due_soon.return_value = due_soon_rows
        mock_repo.fetch_brief_no_deadline.return_value = no_deadline_rows
        
        result = await compose_brief_text()
        
        assert "Test Card 1" in result
        assert "Test Card 2" in result
        assert "Test Card 3" in result
