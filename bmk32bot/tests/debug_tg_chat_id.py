#!/usr/bin/env python3
"""
Debug script to check TG_GROUP_CHAT_ID loading.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Check the variable
tg_group_chat_id = os.getenv('TG_GROUP_CHAT_ID', '')
print(f"TG_GROUP_CHAT_ID from os.getenv: '{tg_group_chat_id}'")
print(f"TG_GROUP_CHAT_ID length: {len(tg_group_chat_id)}")
print(f"TG_GROUP_CHAT_ID bool: {bool(tg_group_chat_id)}")

# Try to convert to int
if tg_group_chat_id:
    try:
        chat_id = int(tg_group_chat_id)
        print(f"TG_GROUP_CHAT_ID as int: {chat_id}")
    except ValueError as e:
        print(f"Error converting TG_GROUP_CHAT_ID to int: {e}")
        print(f"TG_GROUP_CHAT_ID repr: {repr(tg_group_chat_id)}")