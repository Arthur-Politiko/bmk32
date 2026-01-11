"""
Wekan client module.

Provides integration with Wekan task management system.
"""

import logging
import httpx
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class WekanClient:
    """Wekan API client."""

    def __init__(self, base_url: str, username: str = "", password: str = ""):
        """Initialize Wekan client."""
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_token = ""
        self.user_id = ""
        # Add timeout and limits to avoid hangs
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )

    async def login(self) -> str:
        """Login to Wekan and get API token."""
        try:
            # Get initial token
            response = await self.client.post(
                f"{self.base_url}/users/login",
                json={
                    "username": self.username,
                    "password": self.password
                }
            )
            response.raise_for_status()
            data = response.json()
            
            self.api_token = data.get('token', '')
            self.user_id = data.get('id', '')
            
            # Set the token for future requests
            self.client.headers.update({
                'Authorization': f'Bearer {self.api_token}'
            })
            
            logger.info("Logged in to source=wekan")
            return self.api_token
        except Exception as e:
            logger.error(f"Failed to login to source=wekan: {e}")
            raise

    async def list_boards(self) -> List[Dict]:
        """List all boards available to the user."""
        if not self.api_token:
            await self.login()
            
        try:
            response = await self.client.get(f"{self.base_url}/api/users/{self.user_id}/boards")
            
            # Handle 401 by relogin and retry once
            if response.status_code == 401:
                logger.info("Got 401, attempting relogin...")
                await self.login()
                # Retry the request
                response = await self.client.get(f"{self.base_url}/api/users/{self.user_id}/boards")
                
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to list boards (source=wekan): {e}")
            raise

    async def list_lists(self, board_id: str) -> List[Dict]:
        """List all lists in a board."""
        if not self.api_token:
            await self.login()
            
        try:
            response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/lists")
            
            # Handle 401 by relogin and retry once
            if response.status_code == 401:
                logger.info("Got 401, attempting relogin...")
                await self.login()
                # Retry the request
                response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/lists")
                
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to list lists for board {board_id} (source=wekan): {e}")
            raise

    async def list_cards(self, board_id: str, list_id: Optional[str] = None) -> List[Dict]:
        """List all cards in a board or specific list."""
        if not self.api_token:
            await self.login()
            
        try:
            if list_id:
                # Get cards from specific list
                response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/lists/{list_id}/cards")
            else:
                # Get all cards from board
                response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/cards")
                
            # Handle 401 by relogin and retry once
            if response.status_code == 401:
                logger.info("Got 401, attempting relogin...")
                await self.login()
                # Retry the request
                if list_id:
                    response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/lists/{list_id}/cards")
                else:
                    response = await self.client.get(f"{self.base_url}/api/boards/{board_id}/cards")
                
            response.raise_for_status()
            data = response.json()
            logger.info(f"Got {len(data)} cards from board {board_id}, list {list_id}")
            logger.debug(f"Cards data: {data}")
            
            # Log detailed information about due dates for first 5 cards only
            for i, card in enumerate(data[:5]):
                card_id = card.get('_id', 'unknown')
                due_at = card.get('dueAt')
                updated_at = card.get('updatedAt')
                logger.debug(f"Card {card_id} - dueAt: {due_at}, updatedAt: {updated_at}")
                
            # If there are more cards, log how many more
            if len(data) > 5:
                logger.debug(f"... and {len(data) - 5} more cards")
                
            return data
        except Exception as e:
            logger.error(f"Failed to list cards from board {board_id}, list {list_id} (source=wekan): {e}")
            raise

    async def get_card(self, card_id: str) -> Dict:
        """Get detailed information about a specific card."""
        if not self.api_token:
            await self.login()
            
        try:
            response = await self.client.get(f"{self.base_url}/api/cards/{card_id}")
            
            # Handle 401 by relogin and retry once
            if response.status_code == 401:
                logger.info("Got 401, attempting relogin...")
                await self.login()
                # Retry the request
                response = await self.client.get(f"{self.base_url}/api/cards/{card_id}")
                
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get card {card_id} (source=wekan): {e}")
            raise

    async def list_users(self) -> List[Dict]:
        """List users in Wekan (requires appropriate permissions)."""
        if not self.api_token:
            await self.login()

        try:
            response = await self.client.get(f"{self.base_url}/api/users")

            if response.status_code == 401:
                logger.info("Got 401, attempting relogin...")
                await self.login()
                response = await self.client.get(f"{self.base_url}/api/users")

            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to list users (source=wekan): {e}")
            raise

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
