"""会话业务层。"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.orm import ChatSession
from app.repositories import chat_message_repo, chat_session_repo


async def ensure_session(db: AsyncSession, thread_id: str, title: str | None = None) -> ChatSession:
    """确保 session 存在；不存在则插入。"""
    return await chat_session_repo.upsert_session(db, thread_id, title=title)


async def list_sessions_for_frontend(db: AsyncSession, limit: int = 50) -> list[ChatSession]:
    return await chat_session_repo.list_sessions(db, limit=limit)


async def clear_session(db: AsyncSession, thread_id: str) -> int:
    """清空指定会话（先消息，再会话）。返回删除的消息条数。"""
    deleted = await chat_message_repo.delete_messages(db, thread_id)
    await chat_session_repo.delete_session(db, thread_id)
    await db.commit()
    return deleted
