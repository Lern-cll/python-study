"""FastAPI 应用工厂。"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.common.logger import get_logger
from app.core.checkpointer import close_checkpointer, get_checkpointer
from app.core.database import close_db, init_db
from app.core.settings import get_settings

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    """启动时建表、初始化 Checkpointer；关闭时回收资源。"""
    logger.info("应用启动：初始化数据库...")
    await init_db()
    logger.info("应用启动：初始化 Checkpointer...")
    try:
        await get_checkpointer()
        logger.info("Checkpointer 就绪")
    except Exception as e:
        logger.warning("Checkpointer 初始化失败（可能未配置），继续运行：%s", e)
    yield
    logger.info("应用关闭：清理资源...")
    try:
        await close_checkpointer()
    except Exception:
        pass
    await close_db()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="私人厨师后端",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_v1_router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
