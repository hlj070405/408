"""主 Agent LangGraph。

设计：
- 教学人格恒定不变（SYSTEM_PROMPT + 用户档案注入）
- 记忆整理改为每轮对话结束后自动触发（service.py 里 enqueue），主 Agent 无需手动调用
- 6 个工具：fetch_record / search_similar_questions / show_question_card / show_quiz_card / show_compare_card / update_canvas
- 自定义 tools_node：卡片类工具需要访问 graph state
"""
from __future__ import annotations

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
from app.core.images import build_image_markdown, build_image_urls
from app.modules.agent.tools import build_main_tool_schemas
from app.modules.memory.service import MemoryService
from app.modules.memory.worker import _fetch_record_impl
from app.modules.quiz.models import KnowledgePoint, Question, QuestionSource, QuestionType, Subject, UserAnswer
from app.modules.track.models import UserKnowledgeMastery, UserQuestionNote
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
- 记忆整理已改为每轮对话结束后自动触发，你无需手动调用。

**白板(右侧面板)**
- `update_canvas(markdown)`:更新右侧白板,每次调用替换全部内容。
- 适合推到白板的:系统性的知识梳理、完整推导、对比表、代码、公式、结构化总结。
- 对话里保持自然节奏,长内容沉淀到白板;没有值得留存的结构化内容就不用调。

**卡片(富交互,同一轮可多张)**
- `show_question_card(question_id)`:展示 DB 里的真题/已有题,用户可直接作答并自动入错题本。调用后你会先拿到完整题干、选项、答案、解析,再决定怎么讲。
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
        # 临时降级：deepseek-v4-pro 上游限流 (503 ServiceUnavailable)，先用 flash 顶住。
        # 后续 pro 恢复且需要更高质量推理时，改回 settings.DASHSCOPE_CHAT_MODEL，
        # 或上 LLMRouter 做自动降级 + Soft Continue 接力。
        model=settings.DASHSCOPE_MEMORY_MODEL,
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
    db: AsyncSession,
    query: str,
    subject: Optional[str],
    top_k: int,
    user_id: Optional[int] = None,
    exclude_attempted: bool = False,
) -> list[dict]:
    rag = RAGService(db)
    req = RAGQueryRequest(
        query=query,
        subject=subject,
        doc_type=DOC_TYPE_REAL_EXAM,
        owner_user_id=None,
        include_public=True,
        top_k=top_k * 2 if exclude_attempted else top_k,  # 多拉一些再过滤
    )
    resp = await rag.query(req)
    results = [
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

    # 排除已做过的题
    if exclude_attempted and user_id is not None:
        attempted_qids: set[int] = set()
        if results:
            qids = [r["question_id"] for r in results if r.get("question_id")]
            if qids:
                rows = (await db.execute(
                    select(UserAnswer.question_id)
                    .where(UserAnswer.user_id == user_id, UserAnswer.question_id.in_(qids))
                    .distinct()
                )).scalars().all()
                attempted_qids = set(rows)
        results = [r for r in results if r.get("question_id") not in attempted_qids]
        results = results[:top_k]

    qids = [r["question_id"] for r in results]
    logger.info("[search_similar_questions] query=%r top_k=%d exclude_attempted=%s returned=%d question_ids=%s", query, top_k, exclude_attempted, len(results), qids)
    return results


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
        logger.info("[tools_node] returning cards=%d canvas=%s tool_names=%s",
                     len(new_cards), bool(canvas_md),
                     [tc["name"] for tc in last.tool_calls])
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
            user_id=user_id,
            exclude_attempted=bool(args.get("exclude_attempted", False)),
        ), None

    if name == "show_question_card":
        qid = int(args.get("question_id", 0))
        logger.info("[show_question_card] called with question_id=%s (raw args=%s)", qid, args)
        q = (
            await db.execute(select(Question).where(Question.id == qid))
        ).scalar_one_or_none()
        if not q:
            logger.warning("[show_question_card] NOT FOUND: question_id=%s", qid)
            return {"error": f"题目不存在 id={qid}"}, None
        logger.info("[show_question_card] found question_id=%s year=%s subject=%s, generating card", qid, q.year, q.subject)
        # 题目配图
        image_urls = build_image_urls(q.year, q.number) if (q.year and q.number) else []
        image_md = build_image_markdown(q.year, q.number) if (q.year and q.number) else ""
        card = {
            "type": "question",
            "question_id": q.id,
            "is_real_exam": q.source == QuestionSource.REAL_EXAM,
            "subject": q.subject.value if q.subject else None,
            "year": q.year,
            "images": image_urls,
        }
        # 拉取用户对该题的最新掌握摘要
        mastery_note = None
        if user_id is not None:
            note_row = (
                await db.execute(
                    select(UserQuestionNote)
                    .where(
                        UserQuestionNote.user_id == user_id,
                        UserQuestionNote.question_id == qid,
                    )
                    .order_by(UserQuestionNote.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            mastery_note = note_row.note if note_row else None

        tool_result = {
            "shown": True,
            "question_id": q.id,
            "year": q.year,
            "subject": q.subject.value if q.subject else None,
            "content": q.content,
            "options": q.options or {},
            "answer": q.answer,
            "explanation": q.explanation or "",
        }
        if mastery_note:
            tool_result["mastery_note"] = mastery_note
        if image_urls:
            tool_result["images"] = image_urls
            tool_result["image_markdown"] = image_md
        return tool_result, card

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
            parts.append("# 用户档案（长期记忆，只读；每轮对话结束后自动更新）\n" + profile)
        except Exception:  # noqa: BLE001
            logger.exception("加载用户档案失败 user_id=%s", user_id)

        # 知识点掌握度 digest（极压缩 1-2 行）
        try:
            mastery_rows = (await db.execute(
                select(UserKnowledgeMastery)
                .where(UserKnowledgeMastery.user_id == user_id)
            )).scalars().all()
            if mastery_rows:
                # 加载知识点名称
                kp_ids = [m.knowledge_point_id for m in mastery_rows]
                kp_rows = (await db.execute(
                    select(Question.knowledge_point_id, Question.subject)
                    .where(Question.knowledge_point_id.in_(kp_ids))
                    .distinct()
                )).all()
                kp_subject_map = {r[0]: r[1].value if r[1] else "?" for r in kp_rows}

                kp_name_rows = (await db.execute(
                    select(KnowledgePoint.id, KnowledgePoint.name)
                    .where(KnowledgePoint.id.in_(kp_ids))
                )).all()
                kp_name_map = {r[0]: r[1] for r in kp_name_rows}

                tags = []
                for m in mastery_rows:
                    name = kp_name_map.get(m.knowledge_point_id, f"kp{m.knowledge_point_id}")
                    subj = kp_subject_map.get(m.knowledge_point_id, "?").upper()
                    rate = int(m.mastery_level * 100)
                    if m.mastery_level >= 0.8:
                        tags.append(f"{subj}-{name}✓({rate}%)")
                    elif m.mastery_level >= 0.5:
                        tags.append(f"{subj}-{name}⚠({rate}%)")
                    else:
                        tags.append(f"{subj}-{name}✗({rate}%)")
                # 只保留非✓的 + 少数✓做参照，最多 15 个
                weak = [t for t in tags if "✓" not in t]
                ok = [t for t in tags if "✓" in t]
                digest_tags = weak + ok[:3]
                if digest_tags:
                    parts.append("# 掌握度概览\n" + " ".join(digest_tags[:15]))
        except Exception:  # noqa: BLE001
            logger.exception("加载掌握度概览失败 user_id=%s", user_id)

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
            # 题目配图：将图片 URL 以 markdown 格式注入，AI 可直接在回复中引用
            if row.year and row.number:
                img_md = build_image_markdown(row.year, row.number)
                if img_md:
                    q_ctx += f"- 题目配图（直接在回复中引用这些图片即可）:\n{img_md}\n"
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
