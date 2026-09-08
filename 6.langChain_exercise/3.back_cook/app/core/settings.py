"""应用配置（从 .env 读取）。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录 = 3.back_cook/
_PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """集中读取后端配置。"""

    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- LLM ---
    minimax_model_name: str = Field(default="MiniMaxi-M3")
    minimax_api_url: str = Field(default="https://api.minimaxi.com/anthropic")
    minimax_api_key: str = Field(default="")

    # --- Tavily（可选） ---
    tavily_api_key: str = Field(default="")

    # --- 数据库 ---
    database_url: str = Field(default="sqlite+aiosqlite:///./data/cook.db")
    checkpoint_db_path: str = Field(default="./data/checkpoints.db")

    # --- Web ---
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")
    log_level: str = Field(default="INFO")

    # --- 业务参数 ---
    history_default_limit: int = Field(default=100)
    history_max_limit: int = Field(default=500)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取配置单例。"""
    return Settings()
