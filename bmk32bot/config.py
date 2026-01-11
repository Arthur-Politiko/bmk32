"""
Configuration module.

Reads environment variables and provides centralized access to settings.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration from environment variables."""

    BOT_TOKEN = os.getenv('BOT_TOKEN', '')
    DB_HOST = os.getenv('DB_HOST', 'database')
    DB_NAME = os.getenv('DB_NAME', 'telegram_bot')
    DB_USER = os.getenv('DB_USER', 'bot_user')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'bot_password')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_ALL_MESSAGES = os.getenv('LOG_ALL_MESSAGES', 'true').lower() == 'true'

    # Telegram Configuration
    TG_GROUP_CHAT_ID = os.getenv('TG_GROUP_CHAT_ID', '')

    def _parse_csv_list(value: str, default: list[str]) -> list[str]:
        if not value:
            return default
        items = [item.strip() for item in value.split(',')]
        return [item for item in items if item]

    def _parse_int_set(value: str) -> set[int]:
        if not value:
            return set()
        items = [item.strip() for item in value.split(',')]
        result = set()
        for item in items:
            if not item:
                continue
            try:
                result.add(int(item))
            except ValueError:
                continue
        return result

    # Wekan Configuration
    WEKAN_BASE_URL = os.getenv('WEKAN_BASE_URL', 'http://wekan:8080')
    WEKAN_USERNAME = os.getenv('WEKAN_USERNAME', 'bot_user')
    WEKAN_PASSWORD = os.getenv('WEKAN_PASSWORD', 'bot_password')
    # Hardcoded board ID for synchronization
    WEKAN_BOARD_ID = os.getenv('WEKAN_BOARD_ID', '')
    # Alternative ways to specify boards (deprecated in favor of WEKAN_BOARD_ID)
    WEKAN_BOARD_IDS = os.getenv('WEKAN_BOARD_IDS', '')
    WEKAN_BOARD_NAMES = os.getenv('WEKAN_BOARD_NAMES', '')
    # Minimum sync interval is 10 seconds to avoid overwhelming the Wekan server
    WEKAN_SYNC_INTERVAL_SEC = max(10, int(os.getenv('WEKAN_SYNC_INTERVAL_SEC', '120')))
    WEKAN_NOTIFY_MAX_PER_TICK = int(os.getenv('WEKAN_NOTIFY_MAX_PER_TICK', '10'))
    WEKAN_EXCLUDE_LIST_TITLES = _parse_csv_list(
        os.getenv('WEKAN_EXCLUDE_LIST_TITLES', ''),
        ['Done'],
    )
    WEKAN_NOTIFY_ASSIGNMENTS = os.getenv('WEKAN_NOTIFY_ASSIGNMENTS', 'true').lower() == 'true'
    SOURCE_NAMES = _parse_csv_list(
        os.getenv('SOURCE_NAMES', 'wekan'),
        ['wekan'],
    )

    ADMIN_USER_IDS = _parse_int_set(os.getenv('ADMIN_USER_IDS', ''))
    
    # Deadline Configuration
    DEADLINE_WARN_HOURS = int(os.getenv('DEADLINE_WARN_HOURS', '24'))
    DEADLINE_IGNORE_AFTER_DAYS = int(os.getenv('DEADLINE_IGNORE_AFTER_DAYS', '90'))
    OVERDUE_NOTIFY_LOOKBACK_DAYS = int(os.getenv('OVERDUE_NOTIFY_LOOKBACK_DAYS', '90'))
    BRIEF_LIMIT_PER_SECTION = int(os.getenv('BRIEF_LIMIT_PER_SECTION', '5'))

    # LLM Chat Configuration
    LLM_API_KEY = os.getenv('LLM_API_KEY', '')
    LLM_BASE_URL = os.getenv('LLM_BASE_URL', 'https://api.openai.com/v1')
    LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-5')
    CHAT_ENABLED = os.getenv('CHAT_ENABLED', 'false').lower() == 'true'
    CHAT_TRIGGER_MENTION = os.getenv('CHAT_TRIGGER_MENTION', 'true').lower() == 'true'
    CHAT_MAX_CHARS = int(os.getenv('CHAT_MAX_CHARS', '800'))
    CHAT_RATE_LIMIT_PER_USER_SEC = int(os.getenv('CHAT_RATE_LIMIT_PER_USER_SEC', '10'))
    CHAT_SYSTEM_PROMPT = os.getenv(
        'CHAT_SYSTEM_PROMPT',
        'You are a friendly group assistant. Be concise. '
        'Do not perform actions or manage tasks or Wekan. '
        'If asked to create tasks, suggest using /brief, /announce, '
        'or the Wekan web UI.',
    )
    CHAT_ANCHORS = _parse_csv_list(
        os.getenv('CHAT_ANCHORS', ''),
        ['бот,', 'бот:', 'бот ', 'ассистент,', 'эй бот'],
    )

    @classmethod
    def validate(cls):
        """Validate that all required settings are present."""
        if not cls.BOT_TOKEN:
            raise ValueError('BOT_TOKEN is required')


if __name__ == '__main__':
    Config.validate()
    print("Configuration loaded successfully")
