"""
Test script for Wekan synchronization service.
"""
import asyncio
import logging
import sys
import os

# Add the bot directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from config import Config
from services.source_sync_service import SourceSyncService
from db import Database

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_wekan_sync():
    """Test Wekan synchronization service."""
    try:
        # Initialize database
        await Database.initialize(
            host=Config.DB_HOST,
            database=Config.DB_NAME,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD
        )
        logger.info("✅ Database initialized successfully")
        
        # Create sync service
        sync_service = SourceSyncService()
        logger.info("✅ SourceSyncService created")
        
        # Test getting boards to sync
        logger.info("Testing _get_boards_to_sync method...")
        boards = await sync_service._get_boards_to_sync()
        logger.info(f"Found {len(boards)} boards to sync")
        
        if boards:
            board = boards[0]
            board_id = board.get('id')
            board_title = board.get('title', '')
            logger.info(f"First board: ID={board_id}, Title={board_title}")
            
            # Test collecting cards from board
            logger.info("Testing _collect_cards_from_board method...")
            cards = await sync_service._collect_cards_from_board(board)
            logger.info(f"Found {len(cards)} cards in board {board_title}")
            
            if cards:
                card = cards[0]
                card_id = card.get('_id', card.get('id', ''))
                card_title = card.get('title', '')
                logger.info(f"First card: ID={card_id}, Title={card_title}")
                
                # Test updating card states
                logger.info("Testing _update_card_states method...")
                await sync_service._update_card_states([card])
                logger.info("✅ Card states updated successfully")
            else:
                logger.info("No cards found in board")
        else:
            logger.info("No boards found to sync")
            
        logger.info("✅ All tests passed!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise
    finally:
        # Close database connection
        await Database.close()
        logger.info("Database connection closed")

if __name__ == "__main__":
    asyncio.run(test_wekan_sync())
