#!/usr/bin/env python3
"""
Test script to verify configuration loading.
"""

import os
import sys

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../..')

from config import Config

def test_config():
    """Test that configuration is loaded correctly."""
    print("Testing configuration loading...")
    print(f"TG_GROUP_CHAT_ID: '{Config.TG_GROUP_CHAT_ID}'")
    print(f"TG_GROUP_CHAT_ID length: {len(Config.TG_GROUP_CHAT_ID)}")
    print(f"TG_GROUP_CHAT_ID is set: {bool(Config.TG_GROUP_CHAT_ID)}")
    
    # Check if it's a valid chat ID format
    if Config.TG_GROUP_CHAT_ID:
        try:
            chat_id = int(Config.TG_GROUP_CHAT_ID)
            print(f"TG_GROUP_CHAT_ID is valid integer: {chat_id}")
        except ValueError:
            print(f"TG_GROUP_CHAT_ID is not a valid integer: {Config.TG_GROUP_CHAT_ID}")

if __name__ == "__main__":
    test_config()
