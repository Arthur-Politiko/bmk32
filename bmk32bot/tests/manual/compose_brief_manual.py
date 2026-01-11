#!/usr/bin/env python3
"""
Test script to check compose_brief_text function.
"""

import asyncio
import sys
import os

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../..')

# Set up environment variables for testing
os.environ['WEKAN_BASE_URL'] = 'http://wekan:8080'
os.environ['DEADLINE_IGNORE_AFTER_DAYS'] = '90'

from services.task_brief_service import compose_brief_text

async def main():
    """Test the compose_brief_text function."""
    print("Testing compose_brief_text function...")
    try:
        text = await compose_brief_text()
        print("Function executed successfully!")
        print(f"Result type: {type(text)}")
        print(f"Result length: {len(text) if text else 0}")
        if text:
            print("First 500 characters of result:")
            print(text[:500])
        else:
            print("Result is empty")
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
