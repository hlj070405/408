import asyncio
import sys
from logging.config import fileConfig

# psycopg async 在 Windows ProactorEventLoop 下不可用
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ---------- 项目 metadata ----------
from app.core.config import get_settings
from app.core.database import Base

# 确保所有 model 被导入，autogenerate 才能检测到完整 schema
import app.modules.auth.models  # noqa: F401
import app.modules.quiz.models  # noqa: F401
import app.modules.rag.models  # noqa: F401
import app.modules.track.models  # noqa: F401
import app.modules.notebook.models  # noqa: F401
import app.modules.exam.models  # noqa: F401
import app.modules.memory.models  # noqa: F401
import app.modules.conversation.models  # noqa: F401
import app.modules.points.models  # noqa: F401

target_metadata = Base.metadata

# ---------- Alembic Config ----------
config = context.config

# 从 app.core.config 读取 DATABASE_URL 注入 alembic
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
