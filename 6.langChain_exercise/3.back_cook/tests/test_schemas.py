"""Schema 测试。"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest, ChatSessionOut, MessageOut, ToolCall
from app.schemas.oss import OssSignRequest, OssSignResponse


def test_chat_request_minimal():
    req = ChatRequest(thread_id="t1", text="hi")
    assert req.thread_id == "t1"
    assert req.text == "hi"
    assert req.images == []


def test_chat_request_with_images():
    req = ChatRequest(
        thread_id="t1",
        text="看图",
        images=["data:image/png;base64,iVBORw0KGgo="],
    )
    assert len(req.images) == 1
    assert req.images[0].startswith("data:image/png;base64,")


def test_chat_request_thread_id_required():
    with pytest.raises(ValidationError):
        ChatRequest(thread_id="", text="x")  # type: ignore[arg-type]


def test_chat_request_thread_id_strip():
    req = ChatRequest(thread_id="  hello  ", text="x")
    assert req.thread_id == "hello"


def test_message_out_with_tool_calls():
    from datetime import datetime, timezone

    m = MessageOut(
        id=1,
        role="assistant",
        content="ok",
        tool_calls=[ToolCall(name="tavily_search", args={"q": "x"})],
        created_at=datetime.now(timezone.utc),
    )
    assert m.tool_calls[0].name == "tavily_search"


def test_chat_session_out():
    from datetime import datetime, timezone

    s = ChatSessionOut(
        thread_id="t1",
        title="番茄",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    assert s.thread_id == "t1"
    assert s.title == "番茄"


def test_oss_schemas():
    req = OssSignRequest(filename="x.png")
    resp = OssSignResponse(upload_url="u", file_url="f", expire_at=1)
    assert resp.upload_url == "u"


def test_oss_filename_required():
    with pytest.raises(ValidationError):
        OssSignRequest(filename="")  # type: ignore[arg-type]
