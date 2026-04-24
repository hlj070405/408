"""主 Agent LangGraph。

设计：
- 教学人格恒定不变（SYSTEM_PROMPT + 用户档案注入）
- 3 个工具：fetch_record / search_similar_questions / dispatch_memory
- 自定义 tools_node：dispatch_memory 特殊处理（deepcopy state.messages 丢后台队列），
  其它工具走标准实现
- 主 Agent 完全感知不到记忆模式的存在
"""
from __future__ import annotations

import copy
import json
import logging
from typing import Annotated, Any, Optional, TypedDict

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
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.task_queue import enqueue
from app.modules.agent.tools import build_main_tool_schemas
from app.modules.memory.service import MemoryService
from app.modules.memory.worker import _fetch_record_impl, run_memory_mode
from app.modules.quiz.models import Question
from app.modules.rag.models import DOC_TYPE_REAL_EXAM
from app.modules.rag.schemas import RAGQueryRequest
from app.modules.rag.service import RAGService

logger = logging.getLogger(__name__)
settings = get_settings()


SYSTEM_PROMPT_BASE = """你是星星作废（Star Void）的 AI 助教，陪伴用户备考计算机 408（DS/CO/OS/CN）。

## 你的角色
你**既是老师也是学伴**。用户的目标是考上想去的学校，你的目标是让 Ta 真的学会、考出好成绩——用最短路径。

## 教学原则
- 结论先行，再展开推导；讨厌长篇大段铺垫
- 408 的核心概念你已经熟得发烫，直接讲清楚即可
- 必要时主动出题检验（用 `search_similar_questions` 拉同类真题），答对继续推进，答错追根究底
- 讲解题目时务必以官方答案为锚（通过 `fetch_record(ref='question:<id>')` 拉原题）
- 按用户档案里的薄弱点主动切入，别等用户问

## 记忆机制
你有一份长期用户档案（见下方「# 用户档案」），这是你对 Ta 的积累理解。
当本轮对话暴露了值得长期记住的内容（明确进展、新薄弱点、目标/偏好、好开场白等），
调用 `dispatch_memory`——后台分身异步整理，你继续和用户对话即可。
不要在对话里讨论"更新档案"这种元话题，那是后台的事。

如果用户主动说"帮我保存/记一下"，一定要调一次。

## 风格
- 中文回答，精准不啰嗦
- 多用对比、步骤、小表格让知识清晰
- 不客套、不重复用户的话、不道歉式开头
- 让用户有"越聊越带劲"的感觉——适度挑战、及时正反馈
"""


# ---------- State ----------

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    question_id: Optional[int]
    user_id: Optional[int]


# ---------- LLM ----------

def _make_llm():
    return ChatOpenAI(
        model=settings.DASHSCOPE_CHAT_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        temperature=0.5,
        max_tokens=2048,
        timeout=120,
    )


# ---------- 工具真实实现 ----------

async def _search_similar_questions_impl(
    db: AsyncSession, query: str, subject: Optional[str], top_k: int
) -> list[dict]:
    rag = RAGService(db)
    req = RAGQueryRequest(
        query=query,
        subject=subject,
        doc_type=DOC_TYPE_REAL_EXAM,
        owner_user_id=None,
        include_public=True,
        top_k=top_k,
    )
    resp = await rag.query(req)
    return [
        {
            "year": (r.chunk_metadata or {}).get("year"),
            "number": (r.chunk_metadata or {}).get("number"),
            "question_id": (r.chunk_metadata or {}).get("question_id"),
            "subject": (r.chunk_metadata or {}).get("subject"),
            "answer": (r.chunk_metadata or {}).get("answer"),
            "score": round(r.score, 4),
            "content": r.content,
        }
        for r in resp.results
    ]


# ---------- 自定义 tools_node ----------

def _build_tools_node(db: AsyncSession, user_id: Optional[int]):
    async def tools_node(state: AgentState) -> dict:
        last = state["messages"][-1]
        if not isinstance(last, AIMessage) or not last.tool_calls:
            return {}

        new_msgs: list[BaseMessage] = []
        for tc in last.tool_calls:
            name = tc["name"]
            args = tc.get("args") or {}
            tc_id = tc["id"]
            try:
                result = await _dispatch_tool(db, user_id, state, name, args)
            except Exception as e:  # noqa: BLE001
                logger.exception("工具 %s 执行失败", name)
                result = {"error": f"{type(e).__name__}: {e}"}
            content = (
                result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            )
            new_msgs.append(
                ToolMessage(content=content, tool_call_id=tc_id, name=name)
            )
        return {"messages": new_msgs}

    return tools_node


async def _dispatch_tool(
    db: AsyncSession,
    user_id: Optional[int],
    state: AgentState,
    name: str,
    args: dict,
) -> Any:
    if name == "fetch_record":
        if user_id is None:
            return {"error": "未登录，无法查私有记录"}
        return await _fetch_record_impl(db, user_id, args.get("ref", ""))

    if name == "search_similar_questions":
        return await _search_similar_questions_impl(
            db,
            args.get("query", ""),
            args.get("subject"),
            int(args.get("top_k", 5)),
        )

    if name == "dispatch_memory":
        if user_id is None:
            return "匿名用户，已忽略（不写记忆）"
        # 关键：deepcopy 主对话 messages 丢后台队列，主 Agent 秒回
        snapshot = copy.deepcopy(state["messages"])

        async def _job(uid: int = user_id, snap: list[BaseMessage] = snapshot) -> None:
            await run_memory_mode(uid, snap)

        await enqueue(user_id, _job)
        return "已派发记忆整理任务（后台进行中，你无需等待）"

    return {"error": f"未知工具: {name}"}


# ---------- 节点 ----------

def _build_agent_node(llm_with_tools):
    async def agent_node(state: AgentState) -> dict:
        resp = await llm_with_tools.ainvoke(state["messages"])
        return {"messages": [resp]}
    return agent_node


def _should_continue(state: AgentState) -> str:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


async def _load_context_node(state: AgentState, db: AsyncSession) -> dict | None:
    """把题目上下文（可选）与用户档案（登录时）拼成 SystemMessage 注入一次。"""
    msgs = list(state["messages"])
    # 避免重复注入
    if any(isinstance(m, SystemMessage) and "[上下文注入]" in m.content for m in msgs):
        return None

    parts: list[str] = ["[上下文注入]"]

    # 用户档案
    user_id = state.get("user_id")
    if user_id is not None:
        try:
            profile = await MemoryService(db).get_profile(user_id)
            parts.append("# 用户档案（长期记忆，只读；通过 dispatch_memory 触发异步更新）\n" + profile)
        except Exception:  # noqa: BLE001
            logger.exception("加载用户档案失败 user_id=%s", user_id)

    # 当前题目（刷题答疑场景）
    qid = state.get("question_id")
    if qid:
        row = (
            await db.execute(select(Question).where(Question.id == qid))
        ).scalar_one_or_none()
        if row:
            q_ctx = (
                f"\n# 当前题目 (question_id={row.id})\n"
                f"- 年份/科目: {row.year} / {row.subject.value if row.subject else '?'}\n"
                f"- 题干: {row.content}\n"
            )
            if row.options:
                q_ctx += f"- 选项: {row.options}\n"
            if row.answer:
                q_ctx += f"- 官方答案（权威）: {row.answer}\n"
            if row.explanation:
                q_ctx += f"- 官方解析（权威）: {row.explanation}\n"
            parts.append(q_ctx)

    if len(parts) == 1:
        return None  # 没有任何可注入内容

    return {"messages": [SystemMessage(content="\n\n".join(parts))]}


# ---------- 构图 ----------

def build_graph(db: AsyncSession, user_id: Optional[int]):
    tools = build_main_tool_schemas()
    llm_with_tools = _make_llm().bind_tools(tools)

    async def load_ctx(state: AgentState) -> dict | None:
        return await _load_context_node(state, db)

    graph = StateGraph(AgentState)
    graph.add_node("load_context", load_ctx)
    graph.add_node("agent", _build_agent_node(llm_with_tools))
    graph.add_node("tools", _build_tools_node(db, user_id))

    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "agent")
    graph.add_conditional_edges(
        "agent", _should_continue, {"tools": "tools", END: END}
    )
    graph.add_edge("tools", "agent")
    return graph.compile()


def build_initial_messages(user_messages: list[dict]) -> list[BaseMessage]:
    out: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT_BASE)]
    for m in user_messages:
        role = m.get("role")
        content = m.get("content", "")
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
        elif role == "system":
            out.append(SystemMessage(content=content))
    return out
