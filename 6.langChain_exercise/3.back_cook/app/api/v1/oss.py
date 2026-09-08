"""OSS 上传假签名接口。"""
from __future__ import annotations

import time
import uuid

from fastapi import APIRouter

from app.schemas.oss import OssSignRequest, OssSignResponse

router = APIRouter(prefix="/oss", tags=["oss"])


@router.post("/sign", response_model=OssSignResponse)
async def sign_upload(request: OssSignRequest) -> OssSignResponse:
    """返回假签名 URL。实际项目替换为真实 OSS 签名逻辑。"""
    token = uuid.uuid4().hex
    expire = int(time.time()) + 60 * 10  # 10 分钟过期
    filename = request.filename.replace("/", "_")
    upload_url = f"https://fake-oss.local/upload/{token}?expire={expire}&name={filename}"
    file_url = f"https://fake-oss.local/files/{token}/{filename}"
    return OssSignResponse(upload_url=upload_url, file_url=file_url, expire_at=expire)
