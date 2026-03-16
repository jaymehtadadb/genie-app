from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List, Optional

import aiohttp

from .config import get_auth_headers, get_workspace_host

POLL_INTERVAL = 2
MAX_POLL_TIMEOUT = 120


async def _request(
    method: str, path: str, body: Optional[dict] = None
) -> dict[str, Any]:
    host = get_workspace_host()
    url = f"{host}{path}"
    headers = get_auth_headers()
    headers["Content-Type"] = "application/json"

    async with aiohttp.ClientSession() as session:
        kwargs: dict[str, Any] = {"headers": headers}
        if body is not None:
            kwargs["json"] = body

        async with session.request(method, url, **kwargs) as resp:
            resp.raise_for_status()
            text = await resp.text()
            return json.loads(text) if text else {}


async def start_conversation(space_id: str, question: str) -> dict[str, Any]:
    path = f"/api/2.0/genie/spaces/{space_id}/start-conversation"
    return await _request("POST", path, {"content": question})


async def create_followup(
    space_id: str, conversation_id: str, question: str
) -> dict[str, Any]:
    path = f"/api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages"
    return await _request("POST", path, {"content": question})


async def get_message(
    space_id: str, conversation_id: str, message_id: str
) -> dict[str, Any]:
    path = f"/api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages/{message_id}"
    return await _request("GET", path)


async def poll_until_complete(
    space_id: str, conversation_id: str, message_id: str
) -> dict[str, Any]:
    elapsed = 0
    while elapsed < MAX_POLL_TIMEOUT:
        msg = await get_message(space_id, conversation_id, message_id)
        status = msg.get("status")
        if status == "COMPLETED":
            return msg
        if status in ("FAILED", "CANCELLED"):
            error = msg.get("error", {})
            raise RuntimeError(
                f"Genie query {status}: {error.get('message', 'Unknown error')}"
            )
        await asyncio.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL

    raise TimeoutError(f"Genie did not respond within {MAX_POLL_TIMEOUT}s")


async def get_query_result(
    space_id: str,
    conversation_id: str,
    message_id: str,
    attachment_id: str,
) -> dict[str, Any]:
    path = (
        f"/api/2.0/genie/spaces/{space_id}"
        f"/conversations/{conversation_id}"
        f"/messages/{message_id}"
        f"/attachments/{attachment_id}/query-result"
    )
    return await _request("GET", path)


async def send_feedback(
    space_id: str,
    conversation_id: str,
    message_id: str,
    rating: str,
) -> dict[str, Any]:
    path = (
        f"/api/2.0/genie/spaces/{space_id}"
        f"/conversations/{conversation_id}"
        f"/messages/{message_id}/feedback"
    )
    return await _request("POST", path, {"rating": rating})


def extract_attachment_info(msg: Dict[str, Any]) -> Dict[str, Any]:
    """Pull text answer, SQL, and attachment_id from a completed message."""
    attachments = msg.get("attachments") or []
    info: Dict[str, Any] = {
        "text": None,
        "sql": None,
        "attachment_id": None,
        "description": None,
    }
    for att in attachments:
        if att.get("text"):
            info["text"] = att["text"].get("content", "")
        if att.get("query"):
            q = att["query"]
            info["sql"] = q.get("query", "")
            info["description"] = q.get("description", "")
            if att.get("attachment_id"):
                info["attachment_id"] = att["attachment_id"]
    return info
