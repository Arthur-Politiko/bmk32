#!/usr/bin/env python3
"""
Test script to check start_periodic_sync function.
"""

import asyncio
import sys
import os

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../..')

from services.source_sync_runner import start_periodic_sync

# Create a mock bot object
class MockBot:
    async def send_message(self, chat_id, text):
        print(f"Would send message to {chat_id}: {text[:100]}...")

async def main():
    """Test the start_periodic_sync function."""
    print("Testing start_periodic_sync function...")
    try:
        # This will run for a short time and then be cancelled
        task = asyncio.create_task(start_periodic_sync(MockBot()))
        # Wait for 2 seconds to see if it starts correctly
        await asyncio.wait_for(task, timeout=2.0)
    except asyncio.TimeoutError:
        print("Function started successfully (timed out as expected)")
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
