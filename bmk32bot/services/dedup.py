"""
Deduplication and filtering module.

Contains logic for duplicate detection and message filtering.
"""

import logging
from typing import List

logger = logging.getLogger(__name__)


class DedupService:
    """Deduplication and filtering service."""

    def __init__(self):
        """Initialize dedup service."""
        self.seen_hashes = set()

    def get_message_hash(self, chat_id: int, user_id: int, text: str) -> str:
        """Calculate hash for message deduplication."""
        return f"{chat_id}_{user_id}_{text.strip()}"

    def is_duplicate(self, hash_value: str) -> bool:
        """Check if message is a duplicate."""
        if hash_value in self.seen_hashes:
            logger.debug(f"Duplicate detected: {hash_value}")
            return True
        self.seen_hashes.add(hash_value)
        return False

    def filter_messages(self, messages: List[dict]) -> List[dict]:
        """Filter duplicate messages."""
        filtered = []
        for msg in messages:
            hash_val = self.get_message_hash(msg['chat_id'], msg['user_id'], msg['text'])
            if not self.is_duplicate(hash_val):
                filtered.append(msg)
        return filtered
