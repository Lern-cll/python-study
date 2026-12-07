"""GET/DELETE /chat/messages 接口测试。"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_empty_history(client: AsyncClient):
    r = await client.get("/api/v1/chat/messages", params={"thread_id": "t-empty"})
    assert r.status_code == 200
    data = r.json()
    assert data["thread_id"] == "t-empty"
    assert data["messages"] == []


@pytest.mark.asyncio
async def test_delete_empty(client: AsyncClient):
    r = await client.delete("/api/v1/chat/messages", params={"thread_id": "t-empty"})
    assert r.status_code == 200
    data = r.json()
    assert data["thread_id"] == "t-empty"
    assert data["deleted"] == 0


@pytest.mark.asyncio
async def test_thread_id_required_for_get(client: AsyncClient):
    r = await client.get("/api/v1/chat/messages")
    assert r.status_code == 422  # FastAPI 校验失败


@pytest.mark.asyncio
async def test_thread_id_required_for_delete(client: AsyncClient):
    r = await client.delete("/api/v1/chat/messages")
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_get_history_with_seeded_data(client: AsyncClient, app):
    """直接通过 service 写库，再走 GET 接口读出。"""
    from app.core.database import AsyncSessionLocal
    from app.repositories import chat_message_repo, chat_session_repo

    async with AsyncSessionLocal() as s:
        await chat_session_repo.upsert_session(s, "t-seed")
        await chat_message_repo.create_message(s, "t-seed", "user", "hi")
        await chat_message_repo.create_message(s, "t-seed", "assistant", "hello")
        await s.commit()

    r = await client.get("/api/v1/chat/messages", params={"thread_id": "t-seed"})
    assert r.status_code == 200
    data = r.json()
    assert len(data["messages"]) == 2
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][1]["role"] == "assistant"


@pytest.mark.asyncio
async def test_delete_clears_history(client: AsyncClient, app):
    from app.core.database import AsyncSessionLocal
    from app.repositories import chat_message_repo, chat_session_repo

    async with AsyncSessionLocal() as s:
        await chat_session_repo.upsert_session(s, "t-del")
        await chat_message_repo.create_message(s, "t-del", "user", "x")
        await s.commit()

    r = await client.delete("/api/v1/chat/messages", params={"thread_id": "t-del"})
    assert r.status_code == 200
    assert r.json()["deleted"] >= 1

    r2 = await client.get("/api/v1/chat/messages", params={"thread_id": "t-del"})
    assert r2.json()["messages"] == []
