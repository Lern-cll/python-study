"""对话业务层。"""
from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

from langchain.messages import AIMessageChunk, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings import get_settings
from app.schemas.chat import (
    ChatRequest,
    MessageOut,
    ToolCall,
)
from app.services import session_service


_DATA_URL_RE = re.compile(r"^data:(?P<media>[^;]+);base64,(?P<data>.+)$", re.S)


def _parse_data_url(data_url: str) -> dict[str, str] | None:
    """把 dataURL 拆成 Anthropic 多模态的 image block。"""
    m = _DATA_URL_RE.match(data_url.strip())
    if not m:
        return None
    media_type = m.group("media")
    if not media_type.startswith("image/"):
        return None
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": media_type,
            "data": m.group("data"),
        },
    }


def _build_human_content(text: str, images: list[str]) -> list[dict[str, Any]] | str:
    """构造 HumanMessage 的 content：多模态时为 list，纯文本时直接返回 str。"""
    blocks: list[dict[str, Any]] = []
    text = (text or "").strip()
    if text:
        blocks.append({"type": "text", "text": text})
    for img in images or []:
        block = _parse_data_url(img)
        if block:
            blocks.append(block)
    if not blocks:
        # 极端情况：没有文字也没有有效图片
        return text or ""
    if len(blocks) == 1 and blocks[0].get("type") == "text":
        return blocks[0]["text"]
    return blocks


def _extract_text(chunk: Any) -> str:
    """从 AIMessageChunk 中抽取纯文本。"""
    content = getattr(chunk, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for c in content:
            if isinstance(c, dict):
                if c.get("type") == "text":
                    parts.append(c.get("text", ""))
            elif isinstance(c, str):
                parts.append(c)
        return "".join(parts)
    return str(content)


def _extract_tool_calls(chunk: Any) -> list[ToolCall]:
    """从 AIMessageChunk 中抽取工具调用（tool_calls 字段）。"""
    tc = getattr(chunk, "tool_calls", None) or getattr(chunk, "tool_call_chunks", None)
    if not tc:
        return []
    out: list[ToolCall] = []
    for item in tc:
        if isinstance(item, dict):
            name = item.get("name") or ""
            args = item.get("args")
            if isinstance(args, str):
                try:
                    args = json.loads(args) if args else {}
                except Exception:
                    args = {"_raw": args}
            out.append(ToolCall(name=name, args=args or {}))
    return out


async def stream_chat(
    db: AsyncSession,
    request: ChatRequest,
    agent: Any,
) -> AsyncIterator[dict[str, Any]]:
    """调用 Agent 流式生成，逐事件 yield SSE 字典。

    事件类型：
      - {"event": "token", "data": {"text": "..."}}
      - {"event": "tool", "data": {"name": "...", "args": {...}}}
      - {"event": "done", "data": {"thread_id": "..."}}
      - {"event": "error", "data": {"message": "..."}}
    """
    thread_id = request.thread_id
    cfg = {"configurable": {"thread_id": thread_id}}

    # 确保 session 存在
    await session_service.ensure_session(db, thread_id)

    content = _build_human_content(request.text, request.images)
    human_msg = HumanMessage(content=content)

    full_text_parts: list[str] = []
    tool_calls_acc: list[ToolCall] = []

    try:
        async for chunk in agent.astream({"messages": [human_msg]}, cfg, stream_mode="messages"):
            # chunk 可能是 tuple(message, metadata) 或 message 本身
            if isinstance(chunk, tuple):
                message, _meta = chunk
            else:
                message = chunk

            if isinstance(message, AIMessageChunk):
                text = _extract_text(message)
                if text:
                    full_text_parts.append(text)
                    yield {"event": "token", "data": {"text": text}}

                tc = _extract_tool_calls(message)
                for item in tc:
                    tool_calls_acc.append(item)
                    yield {
                        "event": "tool",
                        "data": {"name": item.name, "args": item.args},
                    }
    except Exception as e:
        yield {"event": "error", "data": {"message": str(e)}}
        return

    full_text = "".join(full_text_parts)

    # 落库：用户消息 + 助手消息
    from app.repositories import chat_message_repo  # 局部导入避免循环

    await chat_message_repo.create_message(
        db,
        thread_id=thread_id,
        role="user",
        content=(request.text or "").strip(),
    )
    await chat_message_repo.create_message(
        db,
        thread_id=thread_id,
        role="assistant",
        content=full_text,
        tool_calls=tool_calls_acc or None,
    )
    # 刷新会话时间
    from app.repositories import chat_session_repo

    await chat_session_repo.touch(db, thread_id)
    await db.commit()

    yield {"event": "done", "data": {"thread_id": thread_id}}


async def get_history(
    db: AsyncSession, thread_id: str, limit: int | None = None, offset: int = 0
) -> list[MessageOut]:
    from app.repositories import chat_message_repo

    settings = get_settings()
    if limit is None:
        limit = settings.history_default_limit
    limit = max(1, min(limit, settings.history_max_limit))

    rows = await chat_message_repo.list_messages(db, thread_id, limit=limit, offset=offset)
    out: list[MessageOut] = []
    for r in rows:
        out.append(
            MessageOut(
                id=r.id,
                role=r.role,  # type: ignore[arg-type]
                content=r.content,
                tool_calls=chat_message_repo.decode_tool_calls(r.tool_calls_json),
                created_at=r.created_at,
            )
        )
    return out


async def clear_history(db: AsyncSession, thread_id: str) -> int:
    return await session_service.clear_session(db, thread_id)


def now_iso() -> str:
    return datetime.utcnow().isoformat()
