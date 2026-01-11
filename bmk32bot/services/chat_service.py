"""
LLM chat service.

Provides isolated chat responses without performing any actions.
"""

import logging
import re
from typing import Optional, Tuple

from openai import AsyncOpenAI

from config import Config
from services.rate_limit_service import is_rate_limited

logger = logging.getLogger(__name__)


def should_trigger(message, bot_username: Optional[str], config: Config = Config) -> bool:
    """Decide if the chat should trigger based on /ask or mention."""
    if not config.CHAT_ENABLED:
        return False
    text = getattr(message, "text", "") or ""
    if text.startswith("/ask"):
        return True
    if config.CHAT_TRIGGER_MENTION and bot_username:
        if f"@{bot_username}" in text:
            return True
    lowered = text.lower()
    for anchor in config.CHAT_ANCHORS:
        if anchor and anchor.lower() in lowered:
            return True
    return False


def normalize_user_text(message, bot_username: Optional[str], config: Config = Config) -> str:
    """Normalize input text: strip /ask and leading @botname."""
    text = (getattr(message, "text", "") or "").strip()
    if text.startswith("/ask"):
        text = text[4:].lstrip()
    if bot_username:
        pattern = rf"^@{re.escape(bot_username)}\\b"
        text = re.sub(pattern, "", text).lstrip()
    lowered = text.lower()
    for prefix in config.CHAT_ANCHORS:
        if prefix and lowered.startswith(prefix.lower()):
            text = text[len(prefix):].lstrip()
            break
    return text[: config.CHAT_MAX_CHARS]


async def generate_reply(text: str, user_display: Optional[str] = None) -> str:
    """Generate a reply via OpenAI Responses API."""
    if not Config.LLM_API_KEY:
        return "Сейчас не могу: отсутствует ключ доступа."

    if not text.strip():
        return "Пустой запрос. Напишите, что именно нужно."

    client = AsyncOpenAI(
        api_key=Config.LLM_API_KEY,
        base_url=Config.LLM_BASE_URL,
        timeout=30.0,
    )

    user_hint = f"User: {user_display}\n" if user_display else ""
    prompt = f"{user_hint}{text}"

    try:
        system_prompt = (
            f"{Config.CHAT_SYSTEM_PROMPT} "
            "If the user is not addressing you directly, respond with an empty message."
        )
        response = await client.chat.completions.create(
            model=Config.LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        )
        logger.info("chat request ok")
        return response.choices[0].message.content.strip()
    except Exception:
        logger.info("chat request failed")
        return "Сейчас не могу ответить. Попробуйте чуть позже."


async def handle_chat_message(
    message,
    bot_username: Optional[str],
    config: Config = Config,
) -> Tuple[bool, Optional[str]]:
    """Process chat message and return (handled, reply_text)."""
    if not should_trigger(message, bot_username, config):
        return False, None
    if is_rate_limited(message.from_user.id, config):
        return True, "Слишком часто. Подожди немного."
    user_display = message.from_user.username or str(message.from_user.id)
    text = normalize_user_text(message, bot_username, config)
    reply_text = await generate_reply(text, user_display)
    if not reply_text.strip():
        return True, None
    return True, reply_text
