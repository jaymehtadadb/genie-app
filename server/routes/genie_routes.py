from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional

from ..config import GENIE_SPACE_ID, APP_TITLE, APP_SUBTITLE, HERO_TITLE, HERO_DESCRIPTION, POWERED_BY_TEXT
from ..genie import (
    start_conversation,
    create_followup,
    get_message,
    poll_until_complete,
    get_query_result,
    extract_attachment_info,
    send_feedback,
)
router = APIRouter(prefix="/genie", tags=["genie"])


class AskRequest(BaseModel):
    question: str


class FollowUpRequest(BaseModel):
    conversation_id: str
    question: str


class FeedbackRequest(BaseModel):
    conversation_id: str
    message_id: str
    rating: str


@router.get("/config")
async def get_config():
    """Return app configuration to the frontend."""
    return {
        "space_id": GENIE_SPACE_ID,
        "title": APP_TITLE,
        "subtitle": APP_SUBTITLE,
        "hero_title": HERO_TITLE,
        "hero_description": HERO_DESCRIPTION,
        "powered_by": POWERED_BY_TEXT,
    }


@router.post("/ask")
async def ask_question(req: AskRequest) -> dict[str, Any]:
    """Start a new Genie conversation and wait for results."""
    try:
        resp = await start_conversation(GENIE_SPACE_ID, req.question)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Genie API error: {e}")

    conv_id = resp.get("conversation", {}).get("id")
    msg_id = resp.get("message", {}).get("id")
    if not conv_id or not msg_id:
        raise HTTPException(status_code=502, detail="Invalid Genie response")

    try:
        completed = await poll_until_complete(GENIE_SPACE_ID, conv_id, msg_id)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="Genie query timed out")
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    att_info = extract_attachment_info(completed)

    result_data = None
    if att_info["attachment_id"]:
        try:
            result_data = await get_query_result(
                GENIE_SPACE_ID, conv_id, msg_id, att_info["attachment_id"]
            )
        except Exception:
            pass

    columns = []
    rows = []
    if result_data:
        statement = result_data.get("statement_response", {})
        manifest = statement.get("manifest", {})
        schema_cols = manifest.get("schema", {}).get("columns", [])
        columns = [c.get("name", f"col_{i}") for i, c in enumerate(schema_cols)]

        result_obj = statement.get("result", {})
        chunk = result_obj.get("data_typed_array") or []
        if chunk:
            rows = _extract_rows(chunk, schema_cols)
        else:
            chunk_data = result_obj.get("data_array") or []
            rows = chunk_data

    return {
        "conversation_id": conv_id,
        "message_id": msg_id,
        "status": "COMPLETED",
        "text": att_info["text"],
        "sql": att_info["sql"],
        "description": att_info["description"],
        "attachment_id": att_info["attachment_id"],
        "columns": columns,
        "rows": rows,
    }


@router.post("/follow-up")
async def follow_up(req: FollowUpRequest) -> dict[str, Any]:
    """Send a follow-up question in an existing conversation."""
    try:
        resp = await create_followup(
            GENIE_SPACE_ID, req.conversation_id, req.question
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Genie API error: {e}")

    msg_id = resp.get("id")
    if not msg_id:
        raise HTTPException(status_code=502, detail="Invalid Genie response")

    try:
        completed = await poll_until_complete(
            GENIE_SPACE_ID, req.conversation_id, msg_id
        )
    except TimeoutError:
        raise HTTPException(status_code=504, detail="Genie query timed out")
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    att_info = extract_attachment_info(completed)

    result_data = None
    if att_info["attachment_id"]:
        try:
            result_data = await get_query_result(
                GENIE_SPACE_ID, req.conversation_id, msg_id, att_info["attachment_id"]
            )
        except Exception:
            pass

    columns = []
    rows = []
    if result_data:
        statement = result_data.get("statement_response", {})
        manifest = statement.get("manifest", {})
        schema_cols = manifest.get("schema", {}).get("columns", [])
        columns = [c.get("name", f"col_{i}") for i, c in enumerate(schema_cols)]

        result_obj = statement.get("result", {})
        chunk = result_obj.get("data_typed_array") or []
        if chunk:
            rows = _extract_rows(chunk, schema_cols)
        else:
            chunk_data = result_obj.get("data_array") or []
            rows = chunk_data

    return {
        "conversation_id": req.conversation_id,
        "message_id": msg_id,
        "status": "COMPLETED",
        "text": att_info["text"],
        "sql": att_info["sql"],
        "description": att_info["description"],
        "attachment_id": att_info["attachment_id"],
        "columns": columns,
        "rows": rows,
    }


@router.post("/feedback")
async def submit_feedback(req: FeedbackRequest) -> dict[str, Any]:
    """Submit feedback for a Genie message (POSITIVE, NEGATIVE, or NONE)."""
    if req.rating not in ("POSITIVE", "NEGATIVE", "NONE"):
        raise HTTPException(status_code=400, detail="rating must be POSITIVE, NEGATIVE, or NONE")
    try:
        result = await send_feedback(GENIE_SPACE_ID, req.conversation_id, req.message_id, req.rating)
        return {"status": "ok", "rating": req.rating}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Feedback API error: {e}")


def _extract_rows(
    data_typed_array: list, schema_cols: list
) -> list[list]:
    """
    data_typed_array is a list of column-typed objects.
    Each element has a key like 'str_value', 'int_value', etc.
    We transpose it into rows.
    """
    rows: list[list] = []
    if not data_typed_array:
        return rows

    num_rows = 0
    col_values: list[list] = []

    for col_data in data_typed_array:
        values = col_data.get("values") or []
        flat: list = []
        for v in values:
            if isinstance(v, dict):
                val = (
                    v.get("str")
                    or v.get("int64")
                    or v.get("float64")
                    or v.get("bool")
                    or v.get("date")
                    or v.get("timestamp")
                    or ""
                )
                flat.append(val)
            else:
                flat.append(v)
        col_values.append(flat)
        num_rows = max(num_rows, len(flat))

    for i in range(num_rows):
        row = []
        for col in col_values:
            row.append(col[i] if i < len(col) else "")
        rows.append(row)

    return rows
