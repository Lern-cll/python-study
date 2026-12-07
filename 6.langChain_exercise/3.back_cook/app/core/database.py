"""数据库引擎与会话工厂。"""
from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.settings import get_settings


class Base(DeclarativeBase):
    """ORM 基类。"""


def _ensure_sqlite_dir(database_url: str) -> None:
    """sqlite 文件模式下，确保父目录存在。"""
    if not database_url.startswith("sqlite"):
        return
    # 形如 sqlite+aiosqlite:///./data/cook.db
    prefix = "sqlite+aiosqlite:///"
    if database_url.startswith(prefix):
        path_str = database_url[len(prefix):]
        if path_str and path_str != ":memory:":
            p = Path(path_str)
            if p.parent and not p.parent.exists():
                p.parent.mkdir(parents=True, exist_ok=True)


_settings = get_settings()
_ensure_sqlite_dir(_settings.database_url)

engine = create_async_engine(
    _settings.database_url,
    echo=False,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：每个请求一个 session。"""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """启动时建表。"""
    # 导入 ORM 让 metadata 知道所有表
    from app.models import orm  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """关闭引擎。"""
    await engine.dispose()
