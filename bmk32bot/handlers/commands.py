"""
Command handlers module.

Handles bot commands like /ping, /task, /get_task, /status, /reset_db, /brief, etc.
"""

import logging
import re
from datetime import datetime
from aiogram import types
from aiogram.filters import Command
from aiogram.filters.command import CommandObject

from app_state import AppState, ComponentStatus
from config import Config
from db import Database
from services.task_service import TaskService
from services.auth_service import require_admin
from services.task_brief_service import compose_brief_text
from services.chat_service import handle_chat_message
from sources.wekan_identity import find_user_by_email, store_identity_mapping

logger = logging.getLogger(__name__)

def _log_command(message: types.Message):
    """Log incoming command with user id and username."""
    if not message.text or not message.text.startswith("/"):
        return
    username = getattr(message.from_user, "username", None)
    logger.info(
        "command from user_id=%s username=%s text=%s",
        message.from_user.id,
        username or "-",
        message.text,
    )


async def ping_handler(message: types.Message):
    """Handle /ping command."""
    _log_command(message)
    await message.answer("pong")




async def status_handler(message: types.Message):
    """Handle /status command - show application health."""
    _log_command(message)
    status = AppState.get_status()
    status_text = "📊 Статус приложения:\n\n"
    status_text += f"🔷 БД: {status['database']['status']}\n"
    if status['database']['error']:
        status_text += f"   Ошибка: {status['database']['error'][:100]}\n"
    status_text += (
        f"   Попыток переподключения: "
        f"{status['database']['retry_attempts']}/{AppState.db_max_retry_attempts}\n"
    )

    sources = status.get('sources', {})
    status_text += "\n🔷 Источники:\n"
    if sources:
        for name, payload in sources.items():
            status_text += f"   {name}: {payload.get('status')}\n"
            err = payload.get('error')
            if err:
                status_text += f"      Ошибка: {err[:100]}\n"
    else:
        status_text += "   нет данных\n"

    status_text += f"\n📝 Логирование: {status['logging']['status']}\n"
    if status['logging']['error']:
        status_text += f"   Ошибка: {status['logging']['error'][:100]}\n"

    uptime_seconds = int(status['app_uptime'])
    uptime_mins = uptime_seconds // 60
    uptime_secs = uptime_seconds % 60
    status_text += f"\n⏱️ Время работы: {uptime_mins}m {uptime_secs}s\n"

    llm_ok = bool(Config.CHAT_ENABLED and Config.LLM_API_KEY)
    llm_status = "ON" if llm_ok else "OFF"
    status_text += f"\n🤖 LLM: {llm_status}"

    sources_ok = True
    for payload in sources.values():
        if payload.get('status') != ComponentStatus.OK.value:
            sources_ok = False
            break

    all_ok = (
        status['database']['status'] == ComponentStatus.OK.value
        and status['logging']['status'] == ComponentStatus.OK.value
        and sources_ok
        and llm_ok
    )

    if all_ok:
        status_text += "\n\n✅ Все системы функционируют нормально"
    else:
        status_text += "\n\n⚠️ Не все системы функционируют нормально"

    await message.answer(status_text)


async def reset_db_handler(message: types.Message):
    """Handle /reset_db command - manually reset DB status."""
    _log_command(message)
    AppState.force_db_ok()
    logger.info(f"DB status manually reset by user {message.from_user.id}")
    await message.answer("✅ Статус БД сброшен на OK. Попробуйте снова.")


async def task_command_handler(message: types.Message, command: CommandObject, task_service: TaskService):
    """Handle /task command with argument parsing."""
    _log_command(message)
    if not AppState.is_db_available():
        await message.answer("❌ База данных недоступна. Попробуйте позже или используйте /status для подробности.")
        return
    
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
            task_id = await task_service.create_task(
                chat_id=message.chat.id,
                message_id=message.message_id,
                title=task_text,
                assignee=assignee,
                deadline=deadline
            )
            await message.answer(f"✅ Задача сохранена (ID: {task_id})")
        except Exception as e:
            error_str = str(e)
            logger.error(f"Error creating task: {e}")
            
            # Distinguish validation errors from connection errors
            if "not-null constraint" in error_str or "violates" in error_str or "duplicate key" in error_str:
                AppState.mark_db_validation_error(error_str)
                await message.answer(f"❌ Ошибка валидации данных: {error_str[:50]}")
            else:
                AppState.mark_db_error(error_str)
                await message.answer("❌ Ошибка при сохранении задачи. Используйте /status для подробности.")


async def brief_command_handler(message: types.Message, command: CommandObject):
    """Handle /brief and /brief me commands.

    /brief - group summary
    /brief me - personal summary (stub)
    """
    _log_command(message)
    args = (command.args or "").strip()

    if args.lower() == 'me':
        await message.answer("Персональная сводка пока не реализована. Используйте /brief в группе.")
        return

    # Compose and send brief
    try:
        text = await compose_brief_text()
        # If text is empty or None, inform user
        if not text:
            await message.answer("Сводка пуста или доски не найдены.")
        else:
            # Telegram has message length limits; split if necessary
            MAX = 4000
            sections = [s.strip() for s in text.split("\n\n") if s.strip()]
            logger.info(
                "brief compose len=%s sections=%s",
                len(text),
                len(sections),
            )
            if len(text) <= MAX and len(sections) <= 1:
                await message.answer(text)
                logger.info("brief sent single message")
            else:
                for section in sections:
                    if len(section) <= MAX:
                        await message.answer(section)
                        logger.info("brief sent section len=%s", len(section))
                    else:
                        for chunk in section.splitlines():
                            if chunk.strip():
                                await message.answer(chunk)
                        logger.info("brief sent section by lines")
    except Exception as e:
        logger.error(f"Error composing brief: {e}")
        await message.answer("❌ Ошибка при формировании сводки Wekan. Попробуйте позже.")


async def get_task_command_handler(message: types.Message, task_service: TaskService):
    """Handle /get_task command."""
    _log_command(message)
    if not AppState.is_db_available():
        await message.answer("❌ База данных недоступна. Попробуйте позже или используйте /status для подробности.")
        return
    
    if not task_service:
        await message.answer("Сервис задач не инициализирован")
        return
    
    try:
        tasks = await task_service.get_tasks(limit=10)
        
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
        error_str = str(e)
        logger.error(f"Error getting tasks: {e}")
        
        # Distinguish validation errors from connection errors
        if "not-null constraint" in error_str or "violates" in error_str or "duplicate key" in error_str:
            AppState.mark_db_validation_error(error_str)
        else:
            AppState.mark_db_error(error_str)
        await message.answer("❌ Ошибка при получении задач. Используйте /status для подробности.")




async def message_handler(message: types.Message, database: 'Database'):
    """Log all messages to database."""
    bot_username = getattr(message.bot, "username", None)
    if not bot_username:
        try:
            me = await message.bot.get_me()
            bot_username = me.username
        except Exception:
            bot_username = None

    # Skip messages without text (stickers, photos, etc.)
    if not message.text:
        logger.debug(f"[SKIPPED] Non-text message: chat_id={message.chat.id}, user_id={message.from_user.id}, type={message.content_type}")
        return
    
    # Check if we should log all messages or only commands/mentions
    if not Config.LOG_ALL_MESSAGES:
        # Only log commands and mentions
        if not (message.text.startswith('/') or f'@{message.bot.username}' in message.text):
            # Skip non-command, non-mention messages
            return
    
    if AppState.is_db_available():
        try:
            # Get a new connection for this operation
            conn = await database.get_connection()
            try:
                await conn.execute(
                    "INSERT INTO messages (telegram_message_id, chat_id, text, user_id, ts) VALUES ($1, $2, $3, $4, $5)",
                    message.message_id,
                    message.chat.id,
                    message.text,
                    message.from_user.id,
                    datetime.now()
                )
            finally:
                # Always release the connection back to the pool
                await database.release_connection(conn)
        except Exception as e:
            error_str = str(e)
            logger.error(f"Error logging message: {e}")
            
            # Distinguish validation errors from connection errors
            if "not-null constraint" in error_str or "violates" in error_str or "duplicate key" in error_str:
                # Data validation issue - don't mark DB as down
                AppState.mark_db_validation_error(error_str)
            else:
                # Connection or other critical issue
                AppState.mark_db_error(error_str)
    else:
        logger.debug(f"[OFFLINE] message not logged - DB unavailable")

    if Config.CHAT_ENABLED:
        handled, reply_text = await handle_chat_message(message, bot_username, Config)
        if handled:
            if reply_text:
                await message.reply(reply_text)
            return

    # Log to console
    log_line = (
        f"chat_id: {message.chat.id}, user_id: {message.from_user.id}, "
        f"message_id: {message.message_id}, text: {message.text}"
    )
    logger.debug(log_line)
    if Config.LOG_LEVEL.upper() == "DEBUG":
        logger.info(log_line)


async def email_command_handler(message: types.Message, command: CommandObject, database: 'Database'):
    """Handle /email command to save user email."""
    _log_command(message)
    args = command.args or ""
    
    # Check if email is provided
    if not args.strip():
        await message.answer("Пожалуйста, укажите ваш email после команды. Пример: /email user@example.com")
        return
    
    email = args.strip()
    
    # Simple email validation
    if "@" not in email or "." not in email:
        await message.answer("Пожалуйста, введите корректный email адрес.")
        return
    
    # Save email to database
    if AppState.is_db_available():
        try:
            conn = await database.get_connection()
            try:
                # Insert or update user email
                await conn.execute("""
                    INSERT INTO user_identities (sink, sink_user_id, sink_username, email)
                    VALUES ('telegram', $1, $2, $3)
                    ON CONFLICT (sink, sink_user_id)
                    DO UPDATE SET
                        sink_username = EXCLUDED.sink_username,
                        email = EXCLUDED.email,
                        updated_at = CURRENT_TIMESTAMP
                """, message.from_user.id, message.from_user.username, email)
                
                await message.answer(f"✅ Ваш email успешно сохранен: {email}")
            finally:
                await database.release_connection(conn)
        except Exception as e:
            error_str = str(e)
            logger.error(f"Error saving email: {e}")
            AppState.mark_db_error(error_str)
            await message.answer("❌ Ошибка при сохранении email. Попробуйте позже.")
    else:
        await message.answer("❌ База данных недоступна. Попробуйте позже или используйте /status для подробности.")

    # Best-effort: resolve Wekan user id by email and store mapping.
    if Config.WEKAN_BASE_URL and AppState.is_db_available():
        wekan_user = await find_user_by_email(email)
        if wekan_user:
            await store_identity_mapping(message.from_user.id, wekan_user)


async def announce_handler(message: types.Message, command: CommandObject):
    """Handle /announce command - admin-only broadcast."""
    _log_command(message)
    if not await require_admin(message, Config):
        return

    text = (command.args or "").strip()
    if not text:
        await message.answer("Использование: /announce <текст>")
        return

    if not Config.TG_GROUP_CHAT_ID:
        await message.answer("TG_GROUP_CHAT_ID не задан, объявление не отправлено.")
        return

    try:
        chat_id = int(Config.TG_GROUP_CHAT_ID)
    except ValueError:
        chat_id = Config.TG_GROUP_CHAT_ID

    await message.bot.send_message(chat_id=chat_id, text=f"📣 Объявление: {text}")
    await message.answer("✅ Отправлено")
