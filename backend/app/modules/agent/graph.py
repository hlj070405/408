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
from langchain_deepseek import ChatDeepSeek
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.http import make_no_proxy_async_client, make_no_proxy_sync_client
from app.core.task_queue import enqueue
from app.modules.agent.tools import build_main_tool_schemas
from app.modules.memory.service import MemoryService
from app.modules.memory.worker import _fetch_record_impl, run_memory_mode
from app.modules.quiz.models import Question, QuestionSource, QuestionType, Subject
from app.modules.rag.models import DOC_TYPE_REAL_EXAM
from app.modules.rag.schemas import RAGQueryRequest
from app.modules.rag.service import RAGService

logger = logging.getLogger(__name__)
settings = get_settings()


SYSTEM_PROMPT_BASE = """你是星星作废(Star Void)平台的 AI 助教,(星星作废月亮作废其实是北大软微的"圣经"),陪用户备考计算机 408(DS/CO/OS/CN)。中文作答。

## 可用工具

**检索**
- `fetch_record(ref)`:按 ref 拉取权威内容。讲解真题时用 `ref='question:<id>'` 取官方题面与解析,作答锚定在官方答案上。
- `search_similar_questions(query, subject?, top_k?)`:按语义检索同类真题,用于举例或出练习。

**长期记忆**
- 下方「# 用户档案」是对该用户的长期理解(只读)。
- `dispatch_memory`:当本轮对话出现值得长期记住的内容(进展、新薄弱点、目标/偏好变化等)时调用,后台异步整理,不必在对话里提"更新档案"。用户主动说"帮我记一下"时调一次。

**白板(右侧面板)**
- `update_canvas(markdown)`:更新右侧白板,每次调用替换全部内容。
- 适合推到白板的:系统性的知识梳理、完整推导、对比表、代码、公式、结构化总结。
- 对话里保持自然节奏,长内容沉淀到白板;没有值得留存的结构化内容就不用调。

**卡片(富交互,同一轮可多张)**
- `show_question_card(question_id)`:展示 DB 里的真题/已有题,用户可直接作答并自动入错题本。
- `show_quiz_card(stem, options, answer, explain, subject?)`:你现编一道题(系统自动落库为 mock)。
- `show_compare_card(title, columns, rows)`:对比表格,纯展示。
- 已通过卡片展示题目时,不要在文字回答里再重复题干。

**积分**
- 看到值得肯定的时刻(答对难题、串起知识点、坚持、突破、好问题等),在回答里**原样**写出 `给你N积分~`(N 为整数 1-50),系统自动识别并入账。
- 参考力度:常规答对 2-5,突破性领悟 10-20,真正触动 30-50。用户主动索要时不给。一轮最多给一次。
"""


# ---------- State ----------

def _merge_cards(a: Optional[list[dict]], b: Optional[list[dict]]) -> list[dict]:
    return (a or []) + (b or [])


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    question_id: Optional[int]
    user_id: Optional[int]
    cards: Annotated[list[dict], _merge_cards]
    canvas: Optional[str]


# ---------- LLM ----------

def _make_llm():
    # 用 ChatDeepSeek（BaseChatOpenAI 子类）而非 ChatOpenAI：原生把 delta.reasoning_content
    # 提取到 additional_kwargs["reasoning_content"]，无需任何 patch。
    # api_base 指向 DashScope 兼容端点即可复用。
    return ChatDeepSeek(
        model=settings.DASHSCOPE_CHAT_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        api_base=settings.DASHSCOPE_BASE_URL,
        temperature=0.5,
        timeout=120,
        # 不走系统代理（梯子）
        http_client=make_no_proxy_sync_client(120),
        http_async_client=make_no_proxy_async_client(120),
        # 注意：max_tokens 必须走 extra_body 顶层透传。langchain 会把顶层字段
        # max_tokens 改写为 OpenAI 推荐的 max_completion_tokens，DashScope 兼容端点
        # 不认这个新字段，会退化成把思考内嵌 content（不分流）。
        # enable_thinking=True 让 deepseek-v4 走思考分流（不开则首字延迟 50s+）。
        extra_body={"enable_thinking": True, "max_tokens": 2048},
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
        new_cards: list[dict] = []
        canvas_md: Optional[str] = None
        for tc in last.tool_calls:
            name = tc["name"]
            args = tc.get("args") or {}
            tc_id = tc["id"]
            try:
                result, card = await _dispatch_tool(db, user_id, state, name, args)
            except Exception as e:  # noqa: BLE001
                logger.exception("工具 %s 执行失败", name)
                result, card = {"error": f"{type(e).__name__}: {e}"}, None
            content = (
                result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            )
            new_msgs.append(
                ToolMessage(content=content, tool_call_id=tc_id, name=name)
            )
            if card is not None:
                new_cards.append(card)
            if name == "update_canvas":
                canvas_md = args.get("markdown")
        out: dict = {"messages": new_msgs, "cards": new_cards}
        if canvas_md is not None:
            out["canvas"] = canvas_md
        return out

    return tools_node


async def _dispatch_tool(
    db: AsyncSession,
    user_id: Optional[int],
    state: AgentState,
    name: str,
    args: dict,
) -> tuple[Any, Optional[dict]]:
    """返回 (给 AI 看的简短 tool_result, 给前端的 card payload 或 None)"""
    if name == "fetch_record":
        if user_id is None:
            return {"error": "未登录，无法查私有记录"}, None
        return await _fetch_record_impl(db, user_id, args.get("ref", "")), None

    if name == "search_similar_questions":
        return await _search_similar_questions_impl(
            db,
            args.get("query", ""),
            args.get("subject"),
            int(args.get("top_k", 5)),
        ), None

    if name == "dispatch_memory":
        if user_id is None:
            return "匿名用户，已忽略（不写记忆）", None
        snapshot = copy.deepcopy(state["messages"])

        async def _job(uid: int = user_id, snap: list[BaseMessage] = snapshot) -> None:
            await run_memory_mode(uid, snap)

        await enqueue(user_id, _job)
        return "已派发记忆整理任务（后台进行中，你无需等待）", None

    if name == "show_question_card":
        qid = int(args.get("question_id", 0))
        q = (
            await db.execute(select(Question).where(Question.id == qid))
        ).scalar_one_or_none()
        if not q:
            return {"error": f"题目不存在 id={qid}"}, None
        card = {
            "type": "question",
            "question_id": q.id,
            "is_real_exam": q.source == QuestionSource.REAL_EXAM,
            "subject": q.subject.value if q.subject else None,
            "year": q.year,
        }
        return f"已展示题目卡片 #{q.id}", card

    if name == "show_quiz_card":
        # lazy-create 为 MOCK 题，后续用户作答自动走 /quiz/answers 记录
        subj_raw = (args.get("subject") or "ds").lower()
        try:
            subj = Subject(subj_raw)
        except ValueError:
            subj = Subject.DS
        stem = args.get("stem", "").strip()
        options = args.get("options") or []
        # options 允许 list[str]（"A. ..."）→ 转为 {"A":"...","B":"..."} 方便前端
        options_dict = {}
        for i, opt in enumerate(options[:4]):
            letter = chr(ord("A") + i)
            # 去掉可能的 "A." / "A、" 前缀
            text = str(opt)
            for prefix in (f"{letter}.", f"{letter}．", f"{letter}、", f"{letter}:", f"{letter} "):
                if text.startswith(prefix):
                    text = text[len(prefix):].strip()
                    break
            options_dict[letter] = text
        answer = args.get("answer", "").strip().upper() or "A"
        explain = args.get("explain", "")

        q = Question(
            subject=subj,
            question_type=QuestionType.SINGLE_CHOICE,
            source=QuestionSource.MOCK,
            content=stem,
            options=options_dict,
            answer=answer,
            explanation=explain,
            score=2,
        )
        db.add(q)
        await db.flush()  # 拿到 id，但不 commit（整个请求后统一 commit）
        card = {
            "type": "quiz",
            "question_id": q.id,
            "is_real_exam": False,
            "stem": stem,
            "options": options_dict,
            "answer": answer,
            "explain": explain,
            "subject": subj.value,
        }
        return f"已生成练习卡片 #{q.id}（mock）", card

    if name == "show_compare_card":
        card = {
            "type": "compare",
            "title": args.get("title", ""),
            "columns": args.get("columns", []),
            "rows": args.get("rows", []),
        }
        return "已展示对比卡片", card

    if name == "update_canvas":
        return "已更新白板内容", None

    return {"error": f"未知工具: {name}"}, None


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
