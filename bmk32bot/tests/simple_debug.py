#!/usr/bin/env python3
"""
Simple debug script to check TG_GROUP_CHAT_ID loading.
"""

import os

# Check the variable directly from environment
tg_group_chat_id = os.environ.get('TG_GROUP_CHAT_ID', '')
print(f"TG_GROUP_CHAT_ID from os.environ: '{tg_group_chat_id}'")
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

# Check if .env file exists and read it
env_file_path = '.env'
if os.path.exists(env_file_path):
    print(f"\n.env file exists")
    with open(env_file_path, 'r') as f:
        content = f.read()
        print(".env file content:")
        for line in content.split('\n'):
            if 'TG_GROUP_CHAT_ID' in line:
                print(f"  {line}")
else:
    print(f"\n.env file does not exist at {env_file_path}")