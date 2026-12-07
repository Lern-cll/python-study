"""对话 API 路由。"""
from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.checkpointer import get_checkpointer
from app.core.database import get_db
from app.schemas.chat import (
    ChatRequest,
    ClearResponse,
    HistoryResponse,
)
from app.services import chat_service

router = APIRouter(prefix="/chat", tags=["chat"])


def _sse_format(event: str, payload: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """流式对话（SSE）。"""

    async def event_source() -> AsyncIterator[bytes]:
        try:
            checkpointer = await get_checkpointer()
        except Exception as e:
            yield _sse_format("error", {"message": f"checkpointer init failed: {e}"})
            return

        from app.agents.personal_chief import get_agent

        agent = get_agent(checkpointer)

        async for evt in chat_service.stream_chat(db, request, agent):
            yield _sse_format(evt["event"], evt["data"])

    return StreamingResponse(event_source(), media_type="text/event-stream")


@router.get("/messages", response_model=HistoryResponse)
async def get_chat_messages(
    thread_id: str = Query(..., min_length=1, max_length=64),
    limit: int | None = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> HistoryResponse:
    if not thread_id.strip():
        raise HTTPException(status_code=400, detail="thread_id 不能为空")
    messages = await chat_service.get_history(db, thread_id, limit=limit, offset=offset)
    return HistoryResponse(thread_id=thread_id, messages=messages)


@router.delete("/messages", response_model=ClearResponse)
async def clear_chat_messages(
    thread_id: str = Query(..., min_length=1, max_length=64),
    db: AsyncSession = Depends(get_db),
) -> ClearResponse:
    if not thread_id.strip():
        raise HTTPException(status_code=400, detail="thread_id 不能为空")
    deleted = await chat_service.clear_history(db, thread_id)
    return ClearResponse(thread_id=thread_id, deleted=deleted)
