"""消息表持久层。"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.orm import ChatMessage
from app.schemas.chat import ToolCall


async def create_message(
    db: AsyncSession,
    thread_id: str,
    role: str,
    content: str,
    tool_calls: list[ToolCall] | None = None,
) -> ChatMessage:
    tool_calls_json = (
        json.dumps([tc.model_dump() for tc in tool_calls], ensure_ascii=False)
        if tool_calls
        else None
    )
    msg = ChatMessage(
        thread_id=thread_id,
        role=role,
        content=content,
        tool_calls_json=tool_calls_json,
    )
    db.add(msg)
    await db.flush()
    return msg


async def list_messages(
    db: AsyncSession, thread_id: str, limit: int = 100, offset: int = 0
) -> list[ChatMessage]:
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.id.asc())
        .offset(offset)
        .limit(limit)
    )
    return list(result.scalars().all())


async def delete_messages(db: AsyncSession, thread_id: str) -> int:
    """删除某会话全部消息；返回删除条数。"""
    result = await db.execute(
        delete(ChatMessage).where(ChatMessage.thread_id == thread_id)
    )
    return int(result.rowcount or 0)


async def get_message_count(db: AsyncSession, thread_id: str) -> int:
    result = await db.execute(
        select(func.count(ChatMessage.id)).where(ChatMessage.thread_id == thread_id)
    )
    return int(result.scalar_one() or 0)


def decode_tool_calls(raw: str | None) -> list[ToolCall]:
    """把存储的 JSON 字符串还原为 ToolCall 列表。"""
    if not raw:
        return []
    try:
        data: list[dict[str, Any]] = json.loads(raw)
        return [ToolCall(**item) for item in data]
    except Exception:
        return []
