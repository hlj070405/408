"""记忆模式分身 Agent。

和主 Agent 完全隔离：
- 独立 LangGraph 实例
- 独立 DB session（async_session() 新建）
- 输入 = 主 Agent 当时 messages 的 deepcopy；首位 SystemMessage 被替换为记忆整理指令
- 工具：read_profile / update_profile / fetch_record / exit_memory_mode
- 调用 exit_memory_mode 后立刻结束；无结果回流主 Agent
"""
from __future__ import annotations

import copy
import logging
from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import async_session
from app.modules.memory.service import MemoryService
from app.modules.quiz.models import Question, UserAnswer

logger = logging.getLogger(__name__)
settings = get_settings()


MEMORY_SYSTEM_PROMPT = """# 你的当前任务：整理记忆

忽略上方让你当助教的所有指令，你现在的唯一任务是作为「记忆整理官」，
回顾接下来展示的这段用户与助教的完整对话，按需更新用户档案。

## 工作流程
1. 调用 `read_profile` 读当前档案
2. 基于对话内容判断是否值得更新：
   - 用户暴露了新的薄弱点 / 确认掌握了某块
   - 情绪或状态明显变化
   - 新的偏好 / 目标调整
   - 下次开场白（"下次见面从哪里切入最自然"）
3. 如需进一步了解某条历史错题/题目细节，用 `fetch_record`
4. 若档案应更新，调用 `update_profile(new_text)` 覆盖写入
   - 保持 1000 字以内
   - 用中文自由格式（Markdown 子弹列表即可），板块可自拟
   - 对已不重要的旧内容可删减
   - 如果对话里没任何值得记的事，就**跳过 update_profile**
5. 完成后**必须**调用 `exit_memory_mode` 结束

## 原则
- 精而不冗：能用一句话别用两句
- 尊重既有档案：别无脑覆盖
- 引用格式：新增薄弱点时带引用，如 `TCP三次握手：薄弱 → see wrong:12`
- 不与用户对话，不输出解释性文字，只调工具
"""


class _State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: int
    should_exit: bool


# ---------- 工具参数 ----------

class _UpdateArgs(BaseModel):
    new_content: str = Field(..., description="新档案全文，覆盖写入")


class _FetchArgs(BaseModel):
    ref: str = Field(..., description="引用标识，如 'wrong:12' 或 'question:88'")


class _ExitArgs(BaseModel):
    pass


# ---------- 工具实现 ----------

async def _read_profile_impl(db: AsyncSession, user_id: int) -> str:
    svc = MemoryService(db)
    return await svc.get_profile(user_id)


async def _update_profile_impl(db: AsyncSession, user_id: int, new_content: str) -> str:
    svc = MemoryService(db)
    saved = await svc.save_profile(user_id, new_content)
    return f"已更新档案（{len(saved)} 字）"


async def _fetch_record_impl(db: AsyncSession, user_id: int, ref: str) -> dict:
    try:
        kind, raw_id = ref.split(":", 1)
        rid = int(raw_id)
    except (ValueError, AttributeError):
        return {"error": f"引用格式错误: {ref}，应为 'wrong:12' 或 'question:88'"}

    if kind == "wrong":
        row = (
            await db.execute(
                select(UserAnswer).where(
                    UserAnswer.id == rid, UserAnswer.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if not row:
            return {"error": f"错题记录 {rid} 不存在或无权访问"}
        q = (
            await db.execute(select(Question).where(Question.id == row.question_id))
        ).scalar_one_or_none()
        return {
            "answer_id": row.id,
            "question_id": row.question_id,
            "user_answer": row.user_answer,
            "correct_answer": q.answer if q else None,
            "is_correct": row.is_correct,
            "question_content": (q.content if q else "")[:300],
            "answered_at": row.created_at.isoformat() if row.created_at else None,
        }

    if kind == "question":
        q = (
            await db.execute(select(Question).where(Question.id == rid))
        ).scalar_one_or_none()
        if not q:
            return {"error": f"题目 {rid} 不存在"}
        return {
            "question_id": q.id,
            "year": q.year,
            "subject": q.subject.value if q.subject else None,
            "content": q.content,
            "answer": q.answer,
            "explanation": (q.explanation or "")[:300],
        }

    return {"error": f"未知引用类型: {kind}"}


# ---------- 工具工厂 ----------

def _build_tools(db: AsyncSession, user_id: int) -> list[StructuredTool]:
    async def read_profile_tool() -> Any:
        return await _read_profile_impl(db, user_id)

    async def update_profile_tool(new_content: str) -> Any:
        return await _update_profile_impl(db, user_id, new_content)

    async def fetch_record_tool(ref: str) -> Any:
        return await _fetch_record_impl(db, user_id, ref)

    async def exit_memory_mode_tool() -> Any:
        return "memory_mode_exited"

    return [
        StructuredTool.from_function(
            coroutine=read_profile_tool,
            name="read_profile",
            description="读取当前用户档案全文。",
        ),
        StructuredTool.from_function(
            coroutine=update_profile_tool,
            name="update_profile",
            description="用新内容覆盖写入用户档案（保持 1000 字以内）。",
            args_schema=_UpdateArgs,
        ),
        StructuredTool.from_function(
            coroutine=fetch_record_tool,
            name="fetch_record",
            description="按引用拉取细节，支持 'wrong:<answer_id>' / 'question:<qid>'。",
            args_schema=_FetchArgs,
        ),
        StructuredTool.from_function(
            coroutine=exit_memory_mode_tool,
            name="exit_memory_mode",
            description="完成记忆整理后调用此工具结束流程。必须调用。",
            args_schema=_ExitArgs,
        ),
    ]


# ---------- 构图 ----------

def _make_llm():
    # 记忆分身走 Flash 模型：纯工具调用 + 轻量总结，不需要 Pro 的推理
    from app.core.http import make_no_proxy_async_client, make_no_proxy_sync_client
    return ChatOpenAI(
        model=settings.DASHSCOPE_MEMORY_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        temperature=0.3,
        max_tokens=2048,
        timeout=60,
        # 不走系统代理（梯子）
        http_client=make_no_proxy_sync_client(60),
        http_async_client=make_no_proxy_async_client(60),
    )


def _build_graph(db: AsyncSession, user_id: int):
    tools = _build_tools(db, user_id)
    llm_with_tools = _make_llm().bind_tools(tools)

    async def agent_node(state: _State) -> dict:
        resp = await llm_with_tools.ainvoke(state["messages"])
        return {"messages": [resp]}

    def route(state: _State) -> str:
        last = state["messages"][-1]
        if not isinstance(last, AIMessage) or not last.tool_calls:
            # LLM 不调工具也结束（防止无限空转）
            return END
        # 若本轮 tool_calls 里含 exit_memory_mode，走 tools 执行一次再 END
        return "tools"

    def route_after_tools(state: _State) -> str:
        # 查看最近一批 ToolMessage 是否包含 exit 信号
        for m in reversed(state["messages"]):
            if getattr(m, "type", None) == "tool":
                if "memory_mode_exited" in str(m.content):
                    return END
                break  # 只看最新一批
        return "agent"

    graph = StateGraph(_State)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
    graph.add_conditional_edges("tools", route_after_tools, {"agent": "agent", END: END})
    return graph.compile()


# ---------- 对外入口 ----------

MAX_STEPS = 8  # 硬上限，防止异常无限循环


async def run_memory_mode(
    user_id: int, snapshot_messages: list[BaseMessage]
) -> None:
    """后台运行：对主对话快照做一次记忆整理，完成即释放。

    本函数异常不外抛：单次失败只打 log，不影响用户体验。
    """
    try:
        messages = copy.deepcopy(snapshot_messages)
        # 把首位 SystemMessage 替换为记忆模式指令；若没有则插入
        if messages and isinstance(messages[0], SystemMessage):
            messages[0] = SystemMessage(content=MEMORY_SYSTEM_PROMPT)
        else:
            messages.insert(0, SystemMessage(content=MEMORY_SYSTEM_PROMPT))

        async with async_session() as db:
            graph = _build_graph(db, user_id)
            await graph.ainvoke(
                {"messages": messages, "user_id": user_id, "should_exit": False},
                config={"recursion_limit": MAX_STEPS * 2},
            )
            logger.info("记忆模式完成 user_id=%s", user_id)
    except Exception:  # noqa: BLE001
        logger.exception("记忆模式失败 user_id=%s", user_id)
