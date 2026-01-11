"""
Wekan adapter.

Maps Wekan cards into canonical SourceTask records.
"""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, List, Optional, Tuple

from config import Config
from sources.base import SourceTask, SyncCursor, TaskSourceAdapter
from sources.wekan_client import WekanClient


def _parse_iso_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        if value.endswith('Z'):
            aware_dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return aware_dt.replace(tzinfo=None)
        return datetime.fromisoformat(value)
    except Exception:
        return None


class WekanAdapter(TaskSourceAdapter):
    """Wekan source adapter."""

    def __init__(self, client: Optional[WekanClient] = None):
        self.client = client or WekanClient(
            base_url=Config.WEKAN_BASE_URL,
            username=Config.WEKAN_USERNAME,
            password=Config.WEKAN_PASSWORD,
        )
        self.last_stats = {"boards": 0, "lists": 0, "cards": 0}

    @property
    def source_name(self) -> str:
        return "wekan"

    @property
    def capabilities(self) -> set[str]:
        return {"read"}

    async def connect(self) -> None:
        await self.client.login()

    async def healthcheck(self) -> bool:
        try:
            await self.client.login()
            return True
        except Exception:
            return False

    async def fetch_tasks(self, scope: Optional[dict]) -> Iterable[SourceTask]:
        await self.connect()
        boards = await self._get_boards_to_sync(scope)
        tasks: List[SourceTask] = []
        total_lists = 0
        total_cards = 0
        for board in boards:
            board_id = board.get('_id') or board.get('id')
            if not board_id:
                continue
            cards, list_count = await self._collect_cards_from_board(board)
            total_lists += list_count
            total_cards += len(cards)
            tasks.extend(self._map_cards(board, cards))
        self.last_stats = {"boards": len(boards), "lists": total_lists, "cards": total_cards}
        return tasks

    async def fetch_task_changes(
        self,
        scope: Optional[dict],
        cursor: Optional[SyncCursor],
    ) -> Tuple[Iterable[SourceTask], Optional[SyncCursor]]:
        # Wekan MVP: full snapshot only.
        tasks = await self.fetch_tasks(scope)
        return tasks, cursor

    async def _get_boards_to_sync(self, scope: Optional[dict]) -> List[dict]:
        if Config.WEKAN_BOARD_ID:
            try:
                response = await self.client.client.get(
                    f"{self.client.base_url}/api/boards/{Config.WEKAN_BOARD_ID}"
                )
                response.raise_for_status()
                return [response.json()]
            except Exception:
                return []

        if Config.WEKAN_BOARD_IDS:
            board_ids = [bid.strip() for bid in Config.WEKAN_BOARD_IDS.split(",") if bid.strip()]
            boards = []
            for board_id in board_ids:
                try:
                    response = await self.client.client.get(
                        f"{self.client.base_url}/api/boards/{board_id}"
                    )
                    response.raise_for_status()
                    boards.append(response.json())
                except Exception:
                    continue
            return boards

        all_boards = await self.client.list_boards()
        scope_board_ids = []
        if scope and scope.get("board_ids"):
            scope_board_ids = [bid for bid in scope.get("board_ids", []) if bid]
        if scope_board_ids:
            return [board for board in all_boards if board.get("_id") in scope_board_ids]
        if Config.WEKAN_BOARD_NAMES:
            board_names = [name.strip() for name in Config.WEKAN_BOARD_NAMES.split(",") if name.strip()]
            return [board for board in all_boards if board.get("title") in board_names]
        return all_boards

    async def _collect_cards_from_board(self, board: dict) -> Tuple[List[dict], int]:
        board_id = board.get('_id') or board.get('id')
        if not board_id:
            return [], 0
        lists = await self.client.list_lists(board_id)
        all_cards: List[dict] = []
        for list_item in lists:
            list_id = list_item.get('_id') or list_item.get('id')
            if not list_id:
                continue
            try:
                cards = await self.client.list_cards(board_id, list_id)
            except Exception:
                continue
            for card in cards:
                card['boardId'] = board_id
                card['listId'] = list_id
                card['boardTitle'] = board.get('title', '')
                card['listTitle'] = list_item.get('title', '')
            all_cards.extend(cards)
        return all_cards, len(lists)

    def _map_cards(self, board: dict, cards: List[dict]) -> List[SourceTask]:
        mapped: List[SourceTask] = []
        for card in cards:
            card_id = card.get('_id') or card.get('id')
            if not card_id:
                continue
            list_title = card.get('listTitle', '')
            status_category = (
                'done'
                if list_title in Config.WEKAN_EXCLUDE_LIST_TITLES
                else 'unknown'
            )
            updated_at = _parse_iso_dt(card.get('updatedAt')) or datetime.now()
            mapped.append(
                SourceTask(
                    source=self.source_name,
                    source_task_id=card_id,
                    source_updated_at=updated_at,
                    project_id=card.get('boardId', ''),
                    project_name=card.get('boardTitle', ''),
                    container_id=card.get('listId', ''),
                    container_name=list_title,
                    status_category=status_category,
                    title=card.get('title', ''),
                    description=card.get('description', ''),
                    url=None,
                    assignee_ids=card.get('assignees') or [],
                    assignee_names=None,
                    due_at=_parse_iso_dt(card.get('dueAt')),
                    labels=card.get('labelIds'),
                    priority=None,
                    extra=None,
                )
            )
        return mapped
