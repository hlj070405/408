from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional
import secrets
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # App
    APP_NAME: str = "星星作废 Star Void"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/cs408"
    DATABASE_URL_SYNC: str = "postgresql+psycopg://postgres:postgres@localhost:5432/cs408"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Auth
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # DashScope API (阿里云百炼)
    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    # 主 Agent 对话模型（推理+教学，需要高能力）
    # 百炼 2026-04 首发 DeepSeek-V4 系列：deepseek-v4-pro / deepseek-v4-flash
    DASHSCOPE_CHAT_MODEL: str = "deepseek-v4-pro"
    # 记忆分身等"纯工具调用/轻推理"场景的廉价快模型（便宜 + 低延迟）
    DASHSCOPE_MEMORY_MODEL: str = "deepseek-v4-flash"
    DASHSCOPE_EMBEDDING_MODEL: str = "text-embedding-v4"
    # 截断维度，必须 <= 模型原生维度，且需与 DB Vector(N) 匹配
    DASHSCOPE_EMBEDDING_DIM: int = 1024

    # MinerU API (PDF OCR)
    MINERU_API_TOKEN: str = ""
    MINERU_BASE_URL: str = "https://mineru.net/api/v4"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    if not s.SECRET_KEY:
        s.SECRET_KEY = secrets.token_urlsafe(32)
        logger.warning("SECRET_KEY not set via env, using random value. JWTs will not survive restarts — set SECRET_KEY in .env for production.")
    return s
