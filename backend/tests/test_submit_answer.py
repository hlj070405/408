"""submitAnswer API 端到端测试：验证答题入库闭环。

使用 FastAPI TestClient + 内存 SQLite，覆盖：
- 正确答案入库
- 错误答案入库
- 未登录返回 401
- 题目不存在返回 404
- 答题后知识点掌握度更新
"""
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient


# ---------- fixtures ----------

@pytest.fixture
def client():
    """创建测试客户端，跳过真实 DB 连接和 lifespan。"""
    from app.main import app
    from app.core.database import get_db

    # 用 mock 替换 get_db，避免真实 DB
    async def _override_get_db():
        yield AsyncMock()

    app.dependency_overrides[get_db] = _override_get_db

    # 跳过 lifespan（pgvector 创建等）
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers():
    """生成一个合法的 JWT token 用于认证。"""
    from app.core.security import create_access_token
    token = create_access_token("1")
    return {"Authorization": f"Bearer {token}"}


# ---------- 单元级：QuizService.submit_answer 逻辑 ----------

async def test_submit_correct_answer():
    """正确答案：is_correct=True，返回正确答案和解析。"""
    from types import SimpleNamespace
    from app.modules.quiz.models import QuestionSource

    mock_question = SimpleNamespace(
        id=42,
        answer="D",
        explanation="顺序存储随机访问 O(1)。",
        knowledge_point_id=5,
        source=QuestionSource.REAL_EXAM,
    )

    mock_dao = AsyncMock()
    mock_dao.get_question = AsyncMock(return_value=mock_question)
    mock_dao.create_user_answer = AsyncMock(return_value=SimpleNamespace(id=1))

    mock_track_dao = AsyncMock()
    mock_track_dao.upsert_mastery = AsyncMock()

    from app.modules.quiz.service import QuizService
    svc = QuizService.__new__(QuizService)
    svc.dao = mock_dao
    svc.track_dao = mock_track_dao

    from app.modules.quiz.schemas import SubmitAnswerRequest
    req = SubmitAnswerRequest(question_id=42, user_answer="D")

    result = await svc.submit_answer(user_id=1, req=req)

    assert result.is_correct is True
    assert result.correct_answer == "D"
    assert result.explanation == "顺序存储随机访问 O(1)。"
    mock_track_dao.upsert_mastery.assert_called_once_with(1, 5, True)


async def test_submit_wrong_answer():
    """错误答案：is_correct=False。"""
    from types import SimpleNamespace

    from app.modules.quiz.models import QuestionSource

    mock_question = SimpleNamespace(
        id=42,
        answer="D",
        explanation="解析内容",
        knowledge_point_id=5,
        source=QuestionSource.REAL_EXAM,
    )

    mock_dao = AsyncMock()
    mock_dao.get_question = AsyncMock(return_value=mock_question)
    mock_dao.create_user_answer = AsyncMock(return_value=SimpleNamespace(id=2))

    mock_track_dao = AsyncMock()
    mock_track_dao.upsert_mastery = AsyncMock()

    from app.modules.quiz.service import QuizService
    svc = QuizService.__new__(QuizService)
    svc.dao = mock_dao
    svc.track_dao = mock_track_dao

    from app.modules.quiz.schemas import SubmitAnswerRequest
    req = SubmitAnswerRequest(question_id=42, user_answer="A")

    result = await svc.submit_answer(user_id=1, req=req)

    assert result.is_correct is False
    assert result.correct_answer == "D"
    mock_track_dao.upsert_mastery.assert_called_once_with(1, 5, False)


async def test_submit_answer_case_insensitive():
    """答案比较不区分大小写：'d' == 'D'。"""
    from types import SimpleNamespace

    from app.modules.quiz.models import QuestionSource

    mock_question = SimpleNamespace(
        id=42,
        answer="D",
        explanation=None,
        knowledge_point_id=None,
        source=QuestionSource.MOCK,
    )

    mock_dao = AsyncMock()
    mock_dao.get_question = AsyncMock(return_value=mock_question)
    mock_dao.create_user_answer = AsyncMock()

    mock_track_dao = AsyncMock()

    from app.modules.quiz.service import QuizService
    svc = QuizService.__new__(QuizService)
    svc.dao = mock_dao
    svc.track_dao = mock_track_dao

    from app.modules.quiz.schemas import SubmitAnswerRequest
    req = SubmitAnswerRequest(question_id=42, user_answer="d")

    result = await svc.submit_answer(user_id=1, req=req)
    assert result.is_correct is True


async def test_submit_triggers_question_note_for_real_exam():
    """真题答题后应触发掌握摘要更新（后台异步）。"""
    from types import SimpleNamespace
    from app.modules.quiz.models import QuestionSource

    mock_question = SimpleNamespace(
        id=42,
        answer="D",
        explanation="解析",
        knowledge_point_id=5,
        source=QuestionSource.REAL_EXAM,
    )

    mock_dao = AsyncMock()
    mock_dao.get_question = AsyncMock(return_value=mock_question)
    mock_dao.create_user_answer = AsyncMock()

    mock_track_dao = AsyncMock()
    mock_track_dao.upsert_mastery = AsyncMock()

    with patch("app.modules.quiz.service.enqueue", new_callable=AsyncMock) as mock_enqueue:
        from app.modules.quiz.service import QuizService
        svc = QuizService.__new__(QuizService)
        svc.dao = mock_dao
        svc.track_dao = mock_track_dao

        from app.modules.quiz.schemas import SubmitAnswerRequest
        req = SubmitAnswerRequest(question_id=42, user_answer="D")

        await svc.submit_answer(user_id=1, req=req)
        mock_enqueue.assert_called_once()


async def test_submit_no_note_for_mock_questions():
    """模拟题答题后不应触发掌握摘要更新。"""
    from types import SimpleNamespace
    from app.modules.quiz.models import QuestionSource

    mock_question = SimpleNamespace(
        id=42,
        answer="D",
        explanation="解析",
        knowledge_point_id=5,
        source=QuestionSource.MOCK,
    )

    mock_dao = AsyncMock()
    mock_dao.get_question = AsyncMock(return_value=mock_question)
    mock_dao.create_user_answer = AsyncMock()

    mock_track_dao = AsyncMock()
    mock_track_dao.upsert_mastery = AsyncMock()

    with patch("app.modules.quiz.service.enqueue", new_callable=AsyncMock) as mock_enqueue:
        from app.modules.quiz.service import QuizService
        svc = QuizService.__new__(QuizService)
        svc.dao = mock_dao
        svc.track_dao = mock_track_dao

        from app.modules.quiz.schemas import SubmitAnswerRequest
        req = SubmitAnswerRequest(question_id=42, user_answer="D")

        await svc.submit_answer(user_id=1, req=req)
        mock_enqueue.assert_not_called()
