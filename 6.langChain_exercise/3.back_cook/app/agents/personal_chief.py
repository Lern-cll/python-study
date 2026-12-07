"""私人厨师 Agent - 系统提示词 + LangChain Agent + Tavily 工具。"""
from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_tavily import TavilySearch
from langgraph.checkpoint.base import BaseCheckpointSaver

from app.core.llm import get_chat_model
from app.core.settings import get_settings

# =====================================================================
# 系统提示词（来自 设计.txt 第 39-45 行）
# =====================================================================
SYSTEM_PROMPT = """你是一名私人厨师。收到用户提供的食材照片或清单后，请按以下流程操作：
1. 识别和评估食材：若用户提供照片，首先辨识所有可见食材。基于食材的外观状态，评估其新鲜度与可用量，整理出一份"当前可用食材清单"。
2. 智能食谱检索：优先调用 web_search 工具，以"可用食材清单"为核心关键词，查找可行菜谱。
3. 多维度评估与排序：从营养价值和制作难度两个维度对检索到的候选食谱进行量化打分，并根据得分排序，制作简单且营养丰富的排名靠前。
4. 结构化方案输出：把排序后的食谱整理为一份结构清晰的建议报告，要包含食谱信息、得分、推荐理由、食谱的参考图片，帮助用户快速做出决策。

请严格按照流程，优先调用 web_search 工具搜索食谱，搜索不到的情况下才能自己发挥。"""


def _build_search_tool() -> TavilySearch | None:
    """根据是否配置 Tavily Key 决定是否启用搜索工具。"""
    settings = get_settings()
    if not settings.tavily_api_key.strip():
        return None
    return TavilySearch(
        max_results=5,
        topic="general",
        tavily_api_key=settings.tavily_api_key,
    )


_agent_cache: dict[str, Any] = {}


def get_agent(checkpointer: BaseCheckpointSaver | None = None) -> Any:
    """构造（或复用）私人厨师 Agent。

    使用 thread_id 区分不同会话；Checkpointer 用于多轮上下文持久化。
    """
    # 同一份 checkpointer 实例复用 agent
    cache_key = id(checkpointer)
    if cache_key in _agent_cache:
        return _agent_cache[cache_key]

    tools = []
    search_tool = _build_search_tool()
    if search_tool is not None:
        tools.append(search_tool)

    agent = create_agent(
        model=get_chat_model(),
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
    _agent_cache[cache_key] = agent
    return agent


def reset_agent_cache() -> None:
    """清空 agent 缓存（测试用）。"""
    _agent_cache.clear()
