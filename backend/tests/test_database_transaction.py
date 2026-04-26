"""get_db 事务管理测试：验证请求成功自动 commit，异常自动 rollback。

覆盖：
- 正常流程：yield 后自动 commit
- 异常流程：自动 rollback 并向上抛出异常
- flush 后 get_db 统一 commit
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.database import get_db


async def test_get_db_commits_on_success():
    """请求正常完成，get_db 自动 commit。"""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()

    with patch("app.core.database.async_session") as mock_sessionmaker:
        # async_session() 返回 async context manager
        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
        mock_cm.__aexit__ = AsyncMock(return_value=False)
        mock_sessionmaker.return_value = mock_cm

        gen = get_db()
        session = await gen.__anext__()
        assert session is mock_session

        # 模拟请求完成（generator 正常结束）
        try:
            await gen.__anext__()
        except StopAsyncIteration:
            pass

        mock_session.commit.assert_called_once()
        mock_session.rollback.assert_not_called()


async def test_get_db_rollbacks_on_exception():
    """请求中抛出异常，get_db 自动 rollback 并重新抛出。"""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()

    with patch("app.core.database.async_session") as mock_sessionmaker:
        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
        mock_cm.__aexit__ = AsyncMock(return_value=False)
        mock_sessionmaker.return_value = mock_cm

        gen = get_db()
        session = await gen.__anext__()

        # 模拟请求中抛出异常
        with pytest.raises(ValueError, match="test error"):
            try:
                await gen.athrow(ValueError, ValueError("test error"))
            except StopAsyncIteration:
                pass

        mock_session.rollback.assert_called_once()
        mock_session.commit.assert_not_called()


async def test_flush_only_no_premature_commit():
    """DAO 层只 flush 不 commit，由 get_db 统一 commit。
    模拟：DAO flush → 请求结束 → get_db commit。
    """
    mock_session = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.commit = AsyncMock()

    with patch("app.core.database.async_session") as mock_sessionmaker:
        mock_cm = AsyncMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
        mock_cm.__aexit__ = AsyncMock(return_value=False)
        mock_sessionmaker.return_value = mock_cm

        gen = get_db()
        session = await gen.__anext__()

        # 模拟 DAO 调用 flush
        await session.flush()

        # 请求完成
        try:
            await gen.__anext__()
        except StopAsyncIteration:
            pass

        mock_session.flush.assert_called_once()
        mock_session.commit.assert_called_once()
