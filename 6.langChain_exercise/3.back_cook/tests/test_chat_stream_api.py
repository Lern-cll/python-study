"""POST /chat/stream 接口 + chat_service 流式逻辑测试。"""
from __future__ import annotations

import json

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.repositories import chat_message_repo
from app.services.chat_service import stream_chat
from app.agents.personal_chief import reset_agent_cache


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    """简单 SSE 解析：返回 [(event, data), ...]"""
    out: list[tuple[str, dict]] = []
    for chunk in raw.split("\n\n"):
        chunk = chunk.strip()
        if not chunk:
            continue
        ev = ""
        data = ""
        for line in chunk.splitlines():
            if line.startswith("event:"):
                ev = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data += line[len("data:"):].strip()
        if ev and data:
            try:
                out.append((ev, json.loads(data)))
            except Exception:
                pass
    return out


@pytest.mark.asyncio
async def test_stream_chat_yields_events(monkeypatch, fake_agent_stream, app):
    """直接测 service 层：流式 yield 与 DB 落库。"""
    from app.agents import personal_chief

    # reset cache 后注入 fake agent
    reset_agent_cache()
    monkeypatch.setattr(personal_chief, "get_agent", lambda _cp: fake_agent_stream)

    from app.core.database import AsyncSessionLocal
    from app.schemas.chat import ChatRequest

    events: list[tuple[str, dict]] = []
    async with AsyncSessionLocal() as db:
        async for evt in stream_chat(
            db,
            ChatRequest(thread_id="t-stream-1", text="推荐菜"),
            fake_agent_stream,
        ):
            events.append((evt["event"], evt["data"]))

    types = [e[0] for e in events]
    assert "token" in types
    assert "done" in types

    # 合并 token 文本应等于 fake agent 全部文本
    full = "".join(e[1]["text"] for e in events if e[0] == "token")
    assert full == "你好，我是私人厨师。根据搜索结果，番茄炒蛋做法如下..."

    # tool 事件应包含 tavily_search
    tool_events = [e for e in events if e[0] == "tool"]
    assert any(e[1]["name"] == "tavily_search" for e in tool_events)

    # DB 应有 2 条消息
    async with AsyncSessionLocal() as db:
        cnt = await chat_message_repo.get_message_count(db, "t-stream-1")
        assert cnt == 2


@pytest.mark.asyncio
async def test_post_stream_endpoint(client: AsyncClient, monkeypatch, fake_agent_stream, app):
    """走 HTTP 接口：SSE 流能正常返回并解析。"""
    from app.agents import personal_chief

    reset_agent_cache()
    monkeypatch.setattr(personal_chief, "get_agent", lambda _cp: fake_agent_stream)

    body = {
        "thread_id": "t-http-1",
        "text": "你好",
        "images": ["data:image/png;base64,iVBORw0KGgo="],
    }

    async with client.stream("POST", "/api/v1/chat/stream", json=body) as r:
        assert r.status_code == 200
        assert "text/event-stream" in r.headers.get("content-type", "")
        chunks: list[str] = []
        async for line in r.aiter_text():
            chunks.append(line)
        raw = "".join(chunks)

    events = _parse_sse(raw)
    types = [e[0] for e in events]
    assert "done" in types
    assert any(e[0] == "token" for e in events)


@pytest.mark.asyncio
async def test_stream_empty_text_still_works(client: AsyncClient, monkeypatch, fake_agent_stream, app):
    """只发图片不写文字也能正常处理。"""
    from app.agents import personal_chief

    reset_agent_cache()
    monkeypatch.setattr(personal_chief, "get_agent", lambda _cp: fake_agent_stream)

    body = {
        "thread_id": "t-img-only",
        "text": "",
        "images": ["data:image/png;base64,iVBORw0KGgo="],
    }

    async with client.stream("POST", "/api/v1/chat/stream", json=body) as r:
        assert r.status_code == 200
        chunks = [c async for c in r.aiter_text()]
        raw = "".join(chunks)
    events = _parse_sse(raw)
    assert any(e[0] == "done" for e in events)
