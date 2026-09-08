"""LangGraph Checkpointer 工厂（SqliteSaver）。"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.core.settings import get_settings

_saver: Optional[AsyncSqliteSaver] = None
_cm = None  # AsyncSqliteSaver 内部 conn 上下文管理器


async def get_checkpointer() -> AsyncSqliteSaver:
    """获取异步 SqliteSaver 单例。首次调用时初始化表。"""
    global _saver, _cm
    if _saver is None:
        settings = get_settings()
        db_path = settings.checkpoint_db_path
        p = Path(db_path)
        if p.parent and not p.parent.exists():
            p.parent.mkdir(parents=True, exist_ok=True)

        _cm = AsyncSqliteSaver.from_conn_string(db_path)
        _saver = await _cm.__aenter__()
        await _saver.setup()
    return _saver


async def close_checkpointer() -> None:
    """关闭 checkpointer 持有的连接。"""
    global _saver, _cm
    if _cm is not None:
        try:
            await _cm.__aexit__(None, None, None)
        except Exception:
            pass
    _saver = None
    _cm = None
