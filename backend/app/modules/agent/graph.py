"""LangGraph 构建的 408 答疑 Agent。

Graph:
    START
     │
     ▼
  load_context   # 若 question_id 非空，预取官方答案注入 system prompt（答案锚定）
     │
     ▼
   agent  ◄─┐
     │     │
     ▼     │
  tools ───┘   # 模型决定是否调工具；无 tool_calls 则 END
     │
     ▼
    END

设计要点：
- 不强制走 RAG，完全交由 LLM 通过 function calling 决定（US-3.8）
- 官方答案作为 system prompt 锚点注入，降低幻觉（US-4.2）
- 支持流式（astream_events 桥 SSE）
"""
from __future__ import annotations

from typing import Annotated, Optional, TypedDict

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.agent.tools import build_tools
from app.modules.quiz.models import Question

settings = get_settings()


SYSTEM_PROMPT = """你是星星作废（Star Void）的 AI 助教，专门辅导计算机考研 408（数据结构 DS / 计算机组成原理 CO / 操作系统 OS / 计算机网络 CN）。

## 核心原则
1. **答案锚定**：当对话上下文给出了某道题的官方答案和解析，你的讲解必须以此为准，绝不臆造。
2. **通用知识交给你的大脑**：408 的概念、原理（进程 vs 线程、TCP 握手、B+ 树等）你已经熟悉，直接讲清楚即可，不需要反复检索。
3. **检索仅用于以下三件事**（通过工具调用）：
   - 用户问具体某道题/某年考法时 → `get_question_official` 或 `search_similar_questions`
   - 用户问"我笔记里写了什么" → `search_user_notes`
   - 做薄弱点分析时 → `get_user_wrong_history`
4. **因材施教**：若工具返回用户错题多集中在某考点，讲解要更详细；反之点到为止。
5. **可视化友好**：涉及算法执行、页表变化、协议交互时，用清晰的编号步骤或表格。

## 风格
- 中文回答，技术术语精准
- 必要时给出时间/空间复杂度
- 不要反复道歉，不要堆砌模板
- 涉及多个选项辨析时用列表对比
"""


# ---------- State ----------

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    # 会话级上下文，不是 message
    question_id: Optional[int]
    knowledge_point_id: Optional[int]
    user_id: Optional[int]


# ---------- 节点 ----------

def _make_llm():
    """硅基流动 OpenAI 兼容端点"""
    return ChatOpenAI(
        model=settings.SILICONFLOW_CHAT_MODEL,
        api_key=settings.SILICONFLOW_API_KEY,
        base_url=settings.SILICONFLOW_BASE_URL,
        temperature=0.6,
        max_tokens=2048,
        timeout=60,
    )


async def _load_context_node(state: AgentState, db: AsyncSession):
    """若 question_id 非空，预取官方答案并作为 SystemMessage 追加（答案锚定）。
    只在本轮第一次进入时注入，避免重复。
    返回 None = 不更新 state（LangGraph 要求：返回 dict 时必须至少更新一个 state 键）。
    """
    msgs = list(state["messages"])
    # 避免重复注入：检查已有 system 里是否已经带有 "[题目上下文]" 标记
    if any(isinstance(m, SystemMessage) and "[题目上下文]" in m.content for m in msgs):
        return None

    qid = state.get("question_id")
    if not qid:
        return None

    row = (
        await db.execute(select(Question).where(Question.id == qid))
    ).scalar_one_or_none()
    if not row:
        return None

    ctx = (
        f"[题目上下文] 当前用户正在看以下这道题，请以此为锚点讲解：\n"
        f"- question_id = {row.id}\n"
        f"- 年份/科目 = {row.year} / {row.subject.value if row.subject else '?'}\n"
        f"- 题干：{row.content}\n"
    )
    if row.options:
        ctx += f"- 选项：{row.options}\n"
    if row.answer:
        ctx += f"- 官方答案（权威）：{row.answer}\n"
    if row.explanation:
        ctx += f"- 官方解析（权威，讲解时请以此为准）：{row.explanation}\n"

    return {"messages": [SystemMessage(content=ctx)]}


def _build_agent_node(llm_with_tools):
    async def _agent_node(state: AgentState) -> dict:
        # LLM 自己看 messages 决定是否调工具
        response = await llm_with_tools.ainvoke(state["messages"])
        return {"messages": [response]}
    return _agent_node


def _should_continue(state: AgentState) -> str:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


# ---------- 构图 ----------

def build_graph(db: AsyncSession, user_id: Optional[int]):
    """
    每次请求构造一张图：工具被闭包绑定到这次请求的 db/user_id 上。
    这样 tool 里能用 async SQL + RAG 而不用全局状态。
    """
    tools = build_tools(db, user_id)
    llm = _make_llm().bind_tools(tools)

    async def load_ctx(state: AgentState) -> dict:
        return await _load_context_node(state, db)

    graph = StateGraph(AgentState)
    graph.add_node("load_context", load_ctx)
    graph.add_node("agent", _build_agent_node(llm))
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "agent")
    graph.add_conditional_edges("agent", _should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


def build_initial_messages(user_messages: list[dict]) -> list[BaseMessage]:
    """把 API 层传入的 [{role, content}] 转换为 LangChain 消息，并前置 SYSTEM_PROMPT。"""
    out: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in user_messages:
        role = m.get("role")
        content = m.get("content", "")
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
        elif role == "system":
            out.append(SystemMessage(content=content))
        # tool 消息由图内部产生，不从 API 层恢复
    return out
