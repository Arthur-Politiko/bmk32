#!/usr/bin/env python3
"""
Manual test: create a Wekan card with a due date within 24h and verify due_soon.
"""

import asyncio
import os
import subprocess
from datetime import datetime, timedelta, timezone

import httpx
from dotenv import load_dotenv

load_dotenv()


def _resolve_base_url() -> str:
    base_url = os.environ.get("WEKAN_BASE_URL", "http://wekan-app:8080").rstrip("/")
    if "wekan-app" in base_url:
        return "http://localhost:80"
    return base_url


def _run_psql(query: str) -> None:
    try:
        subprocess.run(
            [
                "docker",
                "compose",
                "exec",
                "-T",
                "database",
                "psql",
                "-U",
                os.environ.get("DB_USER", "bot_user"),
                "-d",
                os.environ.get("DB_NAME", "telegram_bot"),
                "-c",
                query,
            ],
            check=True,
            cwd=os.path.join(os.path.dirname(__file__), "../../.."),
        )
    except Exception as exc:
        print(f"DB check failed: {exc}")


async def main() -> None:
    base_url = _resolve_base_url()
    username = os.environ.get("WEKAN_USERNAME", "")
    password = os.environ.get("WEKAN_PASSWORD", "")
    board_id = os.environ.get("WEKAN_BOARD_ID", "")
    list_title = os.environ.get("WEKAN_TEST_LIST_TITLE", "Ideas")
    sync_interval = int(os.environ.get("WEKAN_SYNC_INTERVAL_SEC", "20"))

    if not username or not password or not board_id:
        raise SystemExit("WEKAN_USERNAME/WEKAN_PASSWORD/WEKAN_BOARD_ID must be set")

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{base_url}/users/login",
            json={"username": username, "password": password},
        )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("token")
        user_id = data.get("id")
        if not token or not user_id:
            raise SystemExit("Failed to obtain token/user id")

        client.headers.update({"Authorization": f"Bearer {token}"})

        lists_resp = await client.get(f"{base_url}/api/boards/{board_id}/lists")
        lists_resp.raise_for_status()
        lists = lists_resp.json()
        list_id = None
        for item in lists:
            if item.get("title") == list_title:
                list_id = item.get("_id") or item.get("id")
                break
        if not list_id and lists:
            list_id = lists[0].get("_id") or lists[0].get("id")
        if not list_id:
            raise SystemExit("No list id found")

        swimlanes_resp = await client.get(f"{base_url}/api/boards/{board_id}/swimlanes")
        swimlanes_resp.raise_for_status()
        swimlanes = swimlanes_resp.json()
        swimlane_id = None
        if swimlanes:
            swimlane_id = swimlanes[0].get("_id") or swimlanes[0].get("id")
        if not swimlane_id:
            raise SystemExit("No swimlane id found")

        due_at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat().replace("+00:00", "Z")
        title = f"DUE_SOON_TEST {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        create = await client.post(
            f"{base_url}/api/boards/{board_id}/lists/{list_id}/cards",
            json={
                "title": title,
                "swimlaneId": swimlane_id,
                "authorId": user_id,
                "userId": user_id,
            },
        )
        if create.status_code >= 400:
            print(f"Create failed: {create.status_code} {create.text}")
            create.raise_for_status()
        card = create.json()
        card_id = card.get("_id") or card.get("id")
        print(f"Created card {card_id} with dueAt {due_at}")

        update = await client.put(
            f"{base_url}/api/boards/{board_id}/lists/{list_id}/cards/{card_id}",
            json={"dueAt": due_at, "assignees": [user_id]},
        )
        update.raise_for_status()

        await asyncio.sleep(sync_interval + 10)
        _run_psql(
            "SELECT source_task_id, notified_due_24h FROM tasks_state "
            f"WHERE source = 'wekan' AND source_task_id = '{card_id}';"
        )

        delete = await client.delete(
            f"{base_url}/api/boards/{board_id}/lists/{list_id}/cards/{card_id}",
        )
        if delete.status_code >= 400:
            print(f"Failed to delete card: {delete.status_code} {delete.text}")
        else:
            print(f"Deleted card {card_id} from Wekan")

        _run_psql(
            "DELETE FROM tasks_state "
            f"WHERE source = 'wekan' AND source_task_id = '{card_id}';"
        )


if __name__ == "__main__":
    asyncio.run(main())
