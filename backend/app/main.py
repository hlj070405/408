from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import engine
from app.core.http import http_lifespan
from app.modules.auth.api import router as auth_router
from app.modules.quiz.api import router as quiz_router
from app.modules.rag.api import router as rag_router
from app.modules.agent.api import router as agent_router
from app.modules.track.api import router as track_router
from app.modules.notebook.api import router as notebook_router
from app.modules.exam.api import router as exam_router
from app.modules.real_exam.api import router as real_exam_router
from app.modules.home.api import router as home_router
from app.modules.points.api import router as points_router
from app.modules.conversation.api import router as conversation_router
from app.modules.quiz.image_api import router as image_router

settings = get_settings()
logger = logging.getLogger(__name__)

# 确保所有 models 被导入，这样 Base.metadata 才完整
import app.modules.auth.models  # noqa: F401
import app.modules.quiz.models  # noqa: F401
import app.modules.rag.models  # noqa: F401
import app.modules.track.models  # noqa: F401
import app.modules.notebook.models  # noqa: F401
import app.modules.exam.models  # noqa: F401
import app.modules.memory.models  # noqa: F401
import app.modules.conversation.models  # noqa: F401
import app.modules.points.models  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 生产环境安全校验
    if not settings.DEBUG and settings.SECRET_KEY == "dev-secret-key-change-in-production":
        raise RuntimeError("生产环境 SECRET_KEY 不能使用默认值，请在 .env 中配置")
    # pgvector extension 需要在 migration 之前存在；Alembic 不管 extension，这里保留
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    # Schema 迁移统一由 Alembic 管理，启动前请先执行：
    #   alembic upgrade head
    yield
    async with http_lifespan():
        pass
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="星星作废 Star Void — 408 计算机考研智能辅助平台 · 完全开源",
    lifespan=lifespan,
)

# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"}
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册各模块路由
app.include_router(auth_router, prefix="/api/v1")
app.include_router(quiz_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1")
app.include_router(agent_router, prefix="/api/v1")
app.include_router(track_router, prefix="/api/v1")
app.include_router(notebook_router, prefix="/api/v1")
app.include_router(real_exam_router, prefix="/api/v1")
app.include_router(exam_router, prefix="/api/v1")
app.include_router(home_router, prefix="/api/v1")
app.include_router(points_router, prefix="/api/v1")
app.include_router(conversation_router, prefix="/api/v1")
app.include_router(image_router, prefix="/api/v1")


@app.get("/health", tags=["系统"])
async def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}
