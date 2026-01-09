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

    @classmethod
    def validate(cls):
        """Validate that all required settings are present."""
        if not cls.BOT_TOKEN:
            raise ValueError('BOT_TOKEN is required')


if __name__ == '__main__':
    Config.validate()
    print("Configuration loaded successfully")
