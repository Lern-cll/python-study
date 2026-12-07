"""LLM 配置（MiniMax Anthropic 兼容）。"""
from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic

from app.core.settings import get_settings

_settings = get_settings()

# 兼容 LangChain 的常见 env 变量命名（某些场景会读 ANTHROPIC_API_KEY 等）
os.environ.setdefault("ANTHROPIC_API_KEY", _settings.minimax_api_key)
os.environ.setdefault("ANTHROPIC_BASE_URL", _settings.minimax_api_url)


def get_chat_model() -> ChatAnthropic:
    """构建 ChatModel 客户端（每次新建，避免跨线程复用）。"""
    return ChatAnthropic(
        model=_settings.minimax_model_name,
        base_url=_settings.minimax_api_url,
        api_key=_settings.minimax_api_key,
        max_tokens=2048,
    )
