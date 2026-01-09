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
from handlers.commands import ping_handler, task_handler, get_task_handler

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load configuration
Config.validate()

# Initialize bot and dispatcher
bot = Bot(token=Config.BOT_TOKEN)
dp = Dispatcher()

# Global task service instance
task_service = None

# Register command handlers
@dp.message(Command("ping"))
async def handle_ping(message: types.Message):
    """Handle /ping command."""
    await ping_handler(message)


@dp.message(Command("task"))
async def handle_task(message: types.Message, command: CommandObject):
    """Handle /task command with argument parsing."""
    args = command.args or ""
    
    # Parse task arguments: <text> [@assignee] [deadline]
    pattern = r'^(.*?)(?:\s+@(\w+))?(?:\s+(\d{4}-\d{2}-\d{2}))?$'
    match = re.match(pattern, args.strip())
    
    if not match:
        await message.answer(
            "Неправильный формат команды. Используйте: /task <текст> [@исполнитель] [дедлайн]"
        )
        return
    
    task_text = match.group(1).strip()
    assignee = match.group(2)
    deadline = match.group(3)
    
    # Save task via service
    if task_service:
        try:
            conn = await Database.get_connection()
            task_id = await task_service.create_task(
                chat_id=message.chat.id,
                title=task_text,
                assignee=assignee,
                deadline=deadline
            )
            await message.answer(f"✅ Задача сохранена (ID: {task_id})")
            await conn.release()
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            await message.answer("❌ Ошибка при сохранении задачи")


@dp.message(Command("get_task"))
async def handle_get_tasks(message: types.Message):
    """Handle /get_task command."""
    if not task_service:
        await message.answer("Сервис задач не инициализирован")
        return
    
    try:
        conn = await Database.get_connection()
        tasks = await task_service.get_tasks(limit=10)
        await conn.release()
        
        if not tasks:
            await message.answer("📋 Задачи не найдены")
            return
        
        tasks_text = "📋 Список задач:\n\n"
        for task in tasks:
            tasks_text += f"📌 {task.title}\n"
            tasks_text += f"   Исполнитель: @{task.assignee or 'не назначен'}\n"
            tasks_text += f"   Дедлайн: {task.deadline or 'не указан'}\n"
            tasks_text += f"   Статус: {task.status}\n"
            if task.created_at:
                tasks_text += f"   Создан: {task.created_at.strftime('%Y-%m-%d %H:%M')}\n"
            tasks_text += f"   ID: {task.id}\n\n"
        
        await message.answer(tasks_text)
    except Exception as e:
        logger.error(f"Error getting tasks: {e}")
        await message.answer("❌ Ошибка при получении задач")


# Message logging handler
@dp.message()
async def handle_message(message: types.Message):
    """Log all messages to database."""
    try:
        conn = await Database.get_connection()
        await conn.execute(
            "INSERT INTO messages (telegram_message_id, chat_id, text, user_id, ts) VALUES ($1, $2, $3, $4, $5)",
            message.message_id,
            message.chat.id,
            message.text,
            message.from_user.id,
            datetime.now()
        )
        await conn.release()
    except Exception as e:
        logger.error(f"Error logging message: {e}")
    
    # Log to console
    logger.info(
        f"chat_id: {message.chat.id}, user_id: {message.from_user.id}, "
        f"message_id: {message.message_id}, text: {message.text}"
    )


async def main():
    """Main application entry point."""
    global task_service
    
    try:
        # Initialize database pool
        await Database.initialize(
            host=Config.DB_HOST,
            database=Config.DB_NAME,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD
        )
        logger.info("Database initialized")
        
        # Initialize task service
        conn = await Database.get_connection()
        task_service = TaskService(conn)
        await conn.release()
        logger.info("Task service initialized")
        
    except Exception as e:
        logger.error(f"Error during initialization: {e}")
        raise
    
    try:
        logger.info("Starting bot polling...")
        await dp.start_polling(bot)
    finally:
        await Database.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
