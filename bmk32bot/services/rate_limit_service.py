"""
In-memory rate limiting for chat requests.
"""

import time
from typing import Dict

from config import Config

_last_request_by_user: Dict[int, float] = {}


def is_rate_limited(user_id: int, config: Config = Config) -> bool:
    """Return True if the user is sending requests too frequently."""
    now = time.time()
    last_ts = _last_request_by_user.get(user_id)
    if last_ts is None:
        _last_request_by_user[user_id] = now
        return False
    if now - last_ts < config.CHAT_RATE_LIMIT_PER_USER_SEC:
        return True
    _last_request_by_user[user_id] = now
    return False
