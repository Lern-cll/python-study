"""顶层入口：方便 `uv run uvicorn main:app` 启动。"""
from app.main import app  # noqa: F401
