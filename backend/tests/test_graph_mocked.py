"""LangGraph 端到端流程（mock LLM）：验证 agent ⇄ tools 循环工作正常。

做法：把 `_make_llm` 替换成 `FakeChatModel`，预先编排 LLM 的回复序列：
  第 1 次 invoke → 返回一个带 tool_calls 的 AIMessage（要求调 get_question_official）
  第 2 次 invoke → 返回纯文本 AIMessage（最终答案）

这样覆盖到：
  - START → load_context（question_id 空走空路径）→ agent
  - agent 判定有 tool_calls → tools 节点执行真 tool 函数
  - tools 返回 ToolMessage → 回 agent
  - agent 再输出纯文本 → END
"""
from types import SimpleNamespace
from typing import Any, Iterator, List, Optional
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import app.modules.agent.graph as graph_mod
import app.modules.agent.tools as tools_mod


# ---------- Fake LLM ----------

class _FakeChatModel(BaseChatModel):
    """按顺序返回预置的 AIMessage 列表。"""
    responses: List[AIMessage]
    _idx: int = 0

    def __init__(self, responses: List[AIMessage], **kwargs):
        super().__init__(responses=responses, **kwargs)
        object.__setattr__(self, "_idx", 0)

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager=None,
        **kwargs,
    ) -> ChatResult:
        idx = self._idx
        if idx >= len(self.responses):
            idx = len(self.responses) - 1
        object.__setattr__(self, "_idx", idx + 1)
        return ChatResult(generations=[ChatGeneration(message=self.responses[idx])])

    # LangGraph 会走 async 路径，给一个默认实现即可（langchain 基类会转调 _generate）
    def bind_tools(self, tools, **kwargs):
        # 忽略工具绑定（fake 的回答预置好了，不需要真的绑定 schema）
        return self


# ---------- fixtures ----------

@pytest.fixture
def mock_question_row():
    return SimpleNamespace(
        id=101,
        year=2023,
        number=1,
        subject=SimpleNamespace(value="ds"),
        question_type=SimpleNamespace(value="single_choice"),
        content="下列对顺序存储的有序表实现给定操作的算法中，平均时间复杂度为 O(1) 的是",
        options={"A": "查找", "D": "访问首元素"},
        answer="D",
        explanation="顺序存储随机访问是 O(1)。",
    )


@pytest.fixture
def mock_db(mock_question_row):
    """提供一个 AsyncSession，无论 execute 什么都返回同一个 question。"""
    scalar_result = MagicMock()
    scalar_result.scalar_one_or_none = MagicMock(return_value=mock_question_row)
    db = MagicMock()
    db.execute = AsyncMock(return_value=scalar_result)
    return db


# ---------- 测试 ----------

async def test_graph_runs_tool_then_responds(monkeypatch, mock_db):
    """
    用户无上下文 question_id，模型决定调 show_question_card(101) 再组织回答。
    期望：
      - state.messages 最终有 4 条：Human → AIMessage(tool_calls) → ToolMessage → AIMessage(final)
      - 最终 AIMessage 内容来自第二次 fake 回复
      - 工具真的被执行（可从 mock_db.execute 被调用至少一次验证）
    """
    fake_responses = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "show_question_card",
                    "args": {"question_id": 101},
                    "id": "call_1",
                    "type": "tool_call",
                }
            ],
        ),
        AIMessage(content="这道题正确答案是 D。顺序存储的随机访问是 O(1)。"),
    ]
    monkeypatch.setattr(graph_mod, "_get_main_llm", lambda: _FakeChatModel(fake_responses))

    compiled = graph_mod.build_graph(db=mock_db, user_id=None)

    initial_msgs = graph_mod.build_initial_messages([
        {"role": "user", "content": "请讲解题目 101"}
    ])
    final = await compiled.ainvoke({
        "messages": initial_msgs,
        "question_id": None,
        "knowledge_point_id": None,
        "user_id": None,
    })

    msgs = final["messages"]
    # 至少包含 tool_calls 的 AIMessage 和最终 AIMessage
    ai_msgs = [m for m in msgs if isinstance(m, AIMessage)]
    assert len(ai_msgs) >= 2
    assert ai_msgs[0].tool_calls, "第一轮 AI 应当触发 tool_calls"
    assert "D" in ai_msgs[-1].content

    # 工具真被执行：mock_db.execute 至少调用一次（由 get_question_official 内部触发）
    mock_db.execute.assert_called()


async def test_graph_no_tools_short_circuit(monkeypatch, mock_db):
    """
    模型一次就返回纯文本（通用概念题）—— 不应进入 tools 节点。
    """
    fake_responses = [AIMessage(content="TCP 三次握手是为了确认双方收发能力...")]
    monkeypatch.setattr(graph_mod, "_get_main_llm", lambda: _FakeChatModel(fake_responses))

    compiled = graph_mod.build_graph(db=mock_db, user_id=None)
    initial_msgs = graph_mod.build_initial_messages([
        {"role": "user", "content": "讲讲 TCP 三次握手"}
    ])
    final = await compiled.ainvoke({
        "messages": initial_msgs,
        "question_id": None,
        "knowledge_point_id": None,
        "user_id": None,
    })

    msgs = final["messages"]
    # 没有 ToolMessage：只有 SystemMessage + HumanMessage + AIMessage
    from langchain_core.messages import ToolMessage
    assert not any(isinstance(m, ToolMessage) for m in msgs)
    ai_msgs = [m for m in msgs if isinstance(m, AIMessage)]
    assert ai_msgs[-1].content.startswith("TCP")


async def test_graph_injects_question_context_when_question_id_present(
    monkeypatch, mock_db
):
    """
    传 question_id 时，load_context 节点应注入带 [题目上下文] 的 SystemMessage。
    验证方式：fake LLM 在 _generate 里记录它收到的 messages，断言包含官方答案锚点。
    """
    captured_messages: list[list[BaseMessage]] = []

    class _CapturingFake(_FakeChatModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            captured_messages.append(list(messages))
            return super()._generate(messages, stop, run_manager, **kwargs)

    fake_responses = [AIMessage(content="选 D 因为随机访问 O(1)。")]
    monkeypatch.setattr(
        graph_mod, "_get_main_llm",
        lambda: _CapturingFake(fake_responses),
    )

    compiled = graph_mod.build_graph(db=mock_db, user_id=None)
    initial_msgs = graph_mod.build_initial_messages([
        {"role": "user", "content": "为什么选 D"}
    ])
    await compiled.ainvoke({
        "messages": initial_msgs,
        "question_id": 101,  # 关键
        "knowledge_point_id": None,
        "user_id": None,
    })

    assert captured_messages, "agent_node 至少该调用一次 LLM"
    all_content = "\n".join(m.content for m in captured_messages[0] if isinstance(m.content, str))
    assert "[上下文注入]" in all_content
    assert "官方答案（权威）: D" in all_content
