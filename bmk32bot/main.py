"""
Main application entry point.

Telegram bot with PostgreSQL integration for task management.
"""

import asyncio
import logging
import re
import json
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.filters.command import CommandObject

from config import Config
from db import Database
from models import Task, Message
from services.task_service import TaskService
from handlers.commands import (
    ping_handler,
    status_handler,
    reset_db_handler,
    task_command_handler,
    brief_command_handler,
    get_task_command_handler,
    message_handler,
    email_command_handler,
    announce_handler
)
from app_state import AppState, ComponentStatus
from services.source_sync_runner import start_periodic_sync

# Setup logging with fallback
def setup_logging():
    """Setup logging with fallback to console-only if file logging fails."""
    logger_obj = logging.getLogger()
    
    # Check if handlers already exist to prevent duplicates
    if logger_obj.handlers:
        return logging.getLogger(__name__)
    
    # Set log level from Config
    log_level = getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO)
    logger_obj.setLevel(log_level)
    
    # Console handler (always works)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    logger_obj.addHandler(console_handler)
    
    # File handler (with fallback)
    try:
        file_handler = logging.FileHandler('/var/log/bmk32bot.log')
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger_obj.addHandler(file_handler)
    except Exception as e:
        # Log this warning only once
        if not hasattr(setup_logging, 'file_handler_warning_shown'):
            logger_obj.warning(f"Failed to setup file logging: {e}. Logging to console only.")
            AppState.mark_logging_error(str(e))
            setup_logging.file_handler_warning_shown = True
    
    return logging.getLogger(__name__)


logger = setup_logging()

# Load configuration
Config.validate()

# Initialize bot and dispatcher
bot = Bot(token=Config.BOT_TOKEN)
dp = Dispatcher()

# Global task service instance
task_service = None

# Register command handlers
@dp.message(Command("status"))
async def handle_status(message: types.Message):
    """Handle /status command - show application health."""
    await status_handler(message)


@dp.message(Command("reset_db"))
async def handle_reset_db(message: types.Message):
    """Handle /reset_db command - manually reset DB status."""
    await reset_db_handler(message)


@dp.message(Command("ping"))
async def handle_ping(message: types.Message):
    """Handle /ping command."""
    await ping_handler(message)



@dp.message(Command("task"))
async def handle_task(message: types.Message, command: CommandObject):
    """Handle /task command with argument parsing."""
    await task_command_handler(message, command, task_service)

@dp.message(Command("brief"))
async def handle_brief(message: types.Message, command: CommandObject):
    """Handle /brief and /brief me commands."""
    await brief_command_handler(message, command)


@dp.message(Command("get_task"))
async def handle_get_tasks(message: types.Message):
    """Handle /get_task command."""
    await get_task_command_handler(message, task_service)


@dp.message(Command("email"))
async def handle_email(message: types.Message, command: CommandObject):
    """Handle /email command."""
    await email_command_handler(message, command, Database)


@dp.message(Command("announce"))
async def handle_announce(message: types.Message, command: CommandObject):
    """Handle /announce command."""
    await announce_handler(message, command)


# Message logging handler
@dp.message()
async def handle_message(message: types.Message):
    """Log all messages to database."""
    await message_handler(message, Database)


async def main():
    """Main application entry point with graceful error handling."""
    global task_service
    
    AppState.app_start_time = datetime.now()
    
    # Try to initialize database with retry logic
    max_attempts = AppState.db_max_retry_attempts
    for attempt in range(max_attempts):
        try:
            logger.info(f"Attempting to initialize database... (attempt {attempt + 1}/{max_attempts})")
            # Initialize database pool
            await Database.initialize(
                host=Config.DB_HOST,
                database=Config.DB_NAME,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD
            )
            AppState.mark_db_ok()
            logger.info("✅ Database initialized successfully")
            
            # Initialize task service
            task_service = TaskService()
            # Start source periodic sync in background
            try:
                asyncio.create_task(start_periodic_sync(bot))
                logger.info("Source sync task started")
            except Exception as e:
                logger.error(f"Failed to start source sync task: {e}")
            AppState.reset_retry_counter()
            logger.info("✅ Task service initialized")
            break
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Database initialization failed: {error_msg}")
            AppState.mark_db_error(error_msg)
            
            if attempt < max_attempts - 1:
                logger.info(f"Retrying in 5 seconds... ({attempt + 1}/{max_attempts - 1})")
                await asyncio.sleep(5)
            else:
                logger.warning("⚠️ Max retries reached. Starting bot in degraded mode.")
                logger.warning("Database will be unavailable for task operations, but bot will respond to basic commands.")
    
    try:
        logger.info("🚀 Starting bot polling...")
        await dp.start_polling(bot)
    finally:
        await Database.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
