"""OSS 假签名 Schema。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class OssSignRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)


class OssSignResponse(BaseModel):
    upload_url: str
    file_url: str
    expire_at: int  # unix timestamp
