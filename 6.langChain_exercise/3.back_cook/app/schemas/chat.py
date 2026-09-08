"""对话相关 Pydantic Schema。"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """对话请求体。"""

    thread_id: str = Field(min_length=1, max_length=64, description="会话 ID")
    text: str = Field(default="", description="用户文字消息，可空")
    images: list[str] = Field(
        default_factory=list,
        description="图片 base64 dataURL 列表，如 data:image/png;base64,xxxx",
    )

    @field_validator("thread_id")
    @classmethod
    def _strip_thread_id(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("thread_id 不能为空")
        return v


class ToolCall(BaseModel):
    """工具调用记录。"""

    name: str
    args: dict = Field(default_factory=dict)
    result: str | None = None


class MessageOut(BaseModel):
    """历史消息输出。"""

    id: int
    role: Literal["user", "assistant", "tool", "system"]
    content: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    created_at: datetime


class ChatSessionOut(BaseModel):
    """会话元数据。"""

    thread_id: str
    title: str | None
    created_at: datetime
    updated_at: datetime


class HistoryResponse(BaseModel):
    """获取历史响应。"""

    thread_id: str
    messages: list[MessageOut]


class ClearResponse(BaseModel):
    """清空历史响应。"""

    thread_id: str
    deleted: int
