"""会话表持久层。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.orm import ChatSession


async def get_session(db: AsyncSession, thread_id: str) -> ChatSession | None:
    result = await db.execute(
        select(ChatSession).where(ChatSession.thread_id == thread_id)
    )
    return result.scalar_one_or_none()


async def list_sessions(db: AsyncSession, limit: int = 50) -> list[ChatSession]:
    result = await db.execute(
        select(ChatSession).order_by(ChatSession.updated_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def upsert_session(
    db: AsyncSession, thread_id: str, title: str | None = None
) -> ChatSession:
    """不存在则插入，存在则更新 title / updated_at。"""
    session = await get_session(db, thread_id)
    now = datetime.now(timezone.utc)
    if session is None:
        session = ChatSession(thread_id=thread_id, title=title, created_at=now, updated_at=now)
        db.add(session)
    else:
        if title is not None:
            session.title = title
        session.updated_at = now
    await db.flush()
    return session


async def touch(db: AsyncSession, thread_id: str) -> None:
    """刷新 updated_at。"""
    session = await get_session(db, thread_id)
    if session is not None:
        session.updated_at = datetime.now(timezone.utc)
        await db.flush()


async def delete_session(db: AsyncSession, thread_id: str) -> bool:
    session = await get_session(db, thread_id)
    if session is None:
        return False
    await db.delete(session)
    await db.flush()
    return True
