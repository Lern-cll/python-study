"""测试公共配置：注入内存 SQLite、fake Agent、FakeCheckpointer。"""
from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

# 确保 pyproject.toml 中 pythonpath = ["."] 生效
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# 1) 在导入 app 之前先 patch 设置，避免真实读 .env / 连接真实 DB
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["CHECKPOINT_DB_PATH"] = ":memory:"
os.environ["MINIMAX_API_KEY"] = "test-fake-key"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# 2) patch 真实 LLM：把 langchain_anthropic.ChatAnthropic 替换为 magic mock，
#    避免任何构造/调用尝试访问真实 API。
import langchain_anthropic  # noqa: E402

_fake_llm_instance = MagicMock(name="FakeChatAnthropic")
_fake_llm_cls = MagicMock(
    name="FakeChatAnthropicCls", return_value=_fake_llm_instance
)
langchain_anthropic.ChatAnthropic = _fake_llm_cls  # type: ignore[attr-defined]

# 3) patch Tavily 工具，避免真实联网
import langchain_tavily  # noqa: E402

_fake_tavily_instance = MagicMock(name="FakeTavilySearch")
_fake_tavily_cls = MagicMock(
    name="FakeTavilySearchCls", return_value=_fake_tavily_instance
)
langchain_tavily.TavilySearch = _fake_tavily_cls  # type: ignore[attr-defined]


@pytest.fixture(scope="session")
def event_loop():
    """单事件循环，覆盖所有异步测试。"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def _reset_settings_cache():
    """清空 settings 缓存避免跨测试污染。"""
    from app.core.settings import get_settings

    get_settings.cache_clear()  # type: ignore[attr-defined]
    yield


@pytest_asyncio.fixture
async def db_engine():
    """内存 SQLite 引擎。"""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    # 建表
    from app.core.database import Base
    from app.models import orm  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncIterator[AsyncSession]:
    session_factory = async_sessionmaker(
        db_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def app(monkeypatch):
    """构造 FastAPI app，并把其 get_db 依赖替换为内存 DB。"""
    from app.api.v1 import chat as chat_module
    from app.core import checkpointer as cp_module
    from app.core import database as db_module
    from app.main import create_app

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    from app.core.database import Base
    from app.models import orm  # noqa: F401

    async def _init():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    await _init()

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as s:
            yield s

    # fake checkpointer（InMemorySaver）以避免真实 sqlite 文件
    from langgraph.checkpoint.memory import InMemorySaver

    fake_cp = InMemorySaver()
    _cp_lock_calls = {"n": 0}

    async def fake_get_checkpointer():
        return fake_cp

    async def fake_close_checkpointer():
        return None

    monkeypatch.setattr(db_module, "engine", engine, raising=False)
    monkeypatch.setattr(db_module, "AsyncSessionLocal", session_factory, raising=False)
    monkeypatch.setattr(cp_module, "get_checkpointer", fake_get_checkpointer)
    monkeypatch.setattr(cp_module, "close_checkpointer", fake_close_checkpointer)

    app_obj = create_app()
    app_obj.dependency_overrides[db_module.get_db] = override_get_db

    yield app_obj

    await engine.dispose()


@pytest_asyncio.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def fake_agent_stream():
    """构造一个假 agent，模拟 stream 返回的 AIMessageChunk 序列。"""
    from langchain.messages import AIMessageChunk

    chunks = [
        AIMessageChunk(content="你好"),
        AIMessageChunk(content="，"),
        AIMessageChunk(content="我是私人厨师。"),
        AIMessageChunk(
            content="",
            tool_calls=[
                {"name": "tavily_search", "args": {"query": "番茄炒蛋"}, "id": "1"}
            ],
        ),
        AIMessageChunk(content="根据搜索结果，番茄炒蛋做法如下..."),
    ]

    class FakeAgent:
        async def astream(self, payload: dict, cfg: dict, stream_mode: str = "messages"):
            for ch in chunks:
                yield (ch, {})

    return FakeAgent()
