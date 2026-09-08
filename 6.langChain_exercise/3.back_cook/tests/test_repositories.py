"""Repositories CRUD 测试。"""
from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import chat_message_repo, chat_session_repo
from app.schemas.chat import ToolCall


@pytest.mark.asyncio
async def test_session_upsert_insert(db_session: AsyncSession):
    s = await chat_session_repo.upsert_session(db_session, "t1", title="hi")
    await db_session.commit()
    assert s.thread_id == "t1"
    assert s.title == "hi"


@pytest.mark.asyncio
async def test_session_upsert_update(db_session: AsyncSession):
    await chat_session_repo.upsert_session(db_session, "t1", title="first")
    await db_session.commit()
    s2 = await chat_session_repo.upsert_session(db_session, "t1", title="second")
    await db_session.commit()
    assert s2.title == "second"
    rows = await chat_session_repo.list_sessions(db_session)
    assert len(rows) == 1


@pytest.mark.asyncio
async def test_session_touch(db_session: AsyncSession):
    await chat_session_repo.upsert_session(db_session, "t1")
    await db_session.commit()
    before = (await chat_session_repo.get_session(db_session, "t1")).updated_at
    await chat_session_repo.touch(db_session, "t1")
    await db_session.commit()
    after = (await chat_session_repo.get_session(db_session, "t1")).updated_at
    assert after >= before


@pytest.mark.asyncio
async def test_message_crud(db_session: AsyncSession):
    await chat_session_repo.upsert_session(db_session, "t1")
    await chat_message_repo.create_message(db_session, "t1", "user", "hi")
    await chat_message_repo.create_message(
        db_session,
        "t1",
        "assistant",
        "hello",
        tool_calls=[ToolCall(name="tavily_search", args={"q": "x"})],
    )
    await db_session.commit()

    rows = await chat_message_repo.list_messages(db_session, "t1")
    assert len(rows) == 2
    assert rows[1].role == "assistant"
    tcs = chat_message_repo.decode_tool_calls(rows[1].tool_calls_json)
    assert tcs[0].name == "tavily_search"

    cnt = await chat_message_repo.get_message_count(db_session, "t1")
    assert cnt == 2

    deleted = await chat_message_repo.delete_messages(db_session, "t1")
    assert deleted == 2
    await db_session.commit()
    assert await chat_message_repo.get_message_count(db_session, "t1") == 0


@pytest.mark.asyncio
async def test_delete_missing_session(db_session: AsyncSession):
    ok = await chat_session_repo.delete_session(db_session, "nope")
    assert ok is False
