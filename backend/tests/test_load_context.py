"""_load_context_node：按 question_id 把官方答案注入 SystemMessage（答案锚定核心）。

- question_id 为空 → 什么都不注入
- question_id 命中 → 注入带 [题目上下文] + 官方答案 + 官方解析 的 SystemMessage
- 已经注入过（state 里已有 [题目上下文] SystemMessage） → 不重复注入
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from app.modules.agent.graph import _load_context_node


def _mock_db_returning(question_obj):
    """构造一个 AsyncSession.execute(...).scalar_one_or_none() 返回 question_obj 的 mock。"""
    scalar_result = MagicMock()
    scalar_result.scalar_one_or_none = MagicMock(return_value=question_obj)
    db = MagicMock()
    db.execute = AsyncMock(return_value=scalar_result)
    return db


def _fake_question():
    subject_enum = SimpleNamespace(value="ds")
    return SimpleNamespace(
        id=42,
        year=2023,
        number=5,
        subject=subject_enum,
        content="下列顺序存储有序表的 O(1) 操作是？",
        options={"A": "查找", "D": "访问首元素"},
        answer="D",
        explanation="顺序存储随机访问是 O(1)。",
    )


async def test_no_question_id_returns_empty_update():
    db = MagicMock()
    db.execute = AsyncMock()
    state = {"messages": [HumanMessage(content="Hi")], "question_id": None}

    result = await _load_context_node(state, db)

    assert result is None
    db.execute.assert_not_called()


async def test_injects_system_message_with_official_answer():
    db = _mock_db_returning(_fake_question())
    state = {
        "messages": [HumanMessage(content="为什么选 D")],
        "question_id": 42,
    }

    result = await _load_context_node(state, db)

    assert "messages" in result
    injected = result["messages"][0]
    assert isinstance(injected, SystemMessage)
    assert "[上下文注入]" in injected.content
    assert "question_id=42" in injected.content
    assert "官方答案（权威）: D" in injected.content
    assert "官方解析" in injected.content
    assert "顺序存储随机访问" in injected.content


async def test_no_reinjection_when_context_already_present():
    db = _mock_db_returning(_fake_question())
    state = {
        "messages": [
            SystemMessage(content="[上下文注入] 之前某轮已注入"),
            HumanMessage(content="继续问"),
        ],
        "question_id": 42,
    }

    result = await _load_context_node(state, db)

    assert result is None
    db.execute.assert_not_called()


async def test_question_not_found_returns_empty():
    db = _mock_db_returning(None)
    state = {"messages": [HumanMessage(content="x")], "question_id": 999999}

    result = await _load_context_node(state, db)

    assert result is None
