"""LangGraph Agent 可调用的 4 个核心工具。

设计原则：
- 每个工具都是 async 函数，接 DB session 和 user_id（通过 build_tools 的闭包注入）
- 返回值是结构化 dict 列表，由 LLM 自行决定如何组织成回答
- 工具**永远不返回引用用户鉴权敏感信息**
"""
from __future__ import annotations

from typing import Optional, Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.quiz.models import Question, UserAnswer
from app.modules.rag.models import DOC_TYPE_REAL_EXAM, DOC_TYPE_USER_NOTE
from app.modules.rag.schemas import RAGQueryRequest
from app.modules.rag.service import RAGService


# ---------- Tool 参数 Schema ----------

class SimilarQuestionsArgs(BaseModel):
    query: str = Field(..., description="用于相似题检索的自然语言查询，如 '栈的出栈序列'")
    subject: Optional[str] = Field(None, description="可选科目过滤: ds/co/os/cn")
    top_k: int = Field(5, ge=1, le=20, description="返回的相似题数量")


class UserNotesArgs(BaseModel):
    query: str = Field(..., description="在用户个人笔记中搜索的自然语言查询")
    top_k: int = Field(5, ge=1, le=20)


class QuestionOfficialArgs(BaseModel):
    question_id: int = Field(..., description="题目 ID")


class WrongHistoryArgs(BaseModel):
    subject: Optional[str] = Field(None, description="可选科目过滤: ds/co/os/cn")
    limit: int = Field(10, ge=1, le=50, description="返回最近 N 条错题")


# ---------- Tool 实现 ----------

async def _search_similar_questions(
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


async def _search_user_notes(
    db: AsyncSession, user_id: Optional[int], query: str, top_k: int
) -> list[dict]:
    if user_id is None:
        return []
    rag = RAGService(db)
    req = RAGQueryRequest(
        query=query,
        doc_type=DOC_TYPE_USER_NOTE,
        owner_user_id=user_id,
        include_public=False,
        top_k=top_k,
    )
    resp = await rag.query(req)
    return [
        {
            "document_id": r.document_id,
            "document_title": r.document_title,
            "score": round(r.score, 4),
            "content": r.content,
            "page": (r.chunk_metadata or {}).get("page"),
        }
        for r in resp.results
    ]


async def _get_question_official(db: AsyncSession, question_id: int) -> dict:
    row = (
        await db.execute(select(Question).where(Question.id == question_id))
    ).scalar_one_or_none()
    if not row:
        return {"error": f"题目 {question_id} 不存在"}
    return {
        "question_id": row.id,
        "year": row.year,
        "subject": row.subject.value if row.subject else None,
        "question_type": row.question_type.value if row.question_type else None,
        "content": row.content,
        "options": row.options,
        "official_answer": row.answer,
        "official_explanation": row.explanation,
    }


async def _get_user_wrong_history(
    db: AsyncSession, user_id: Optional[int], subject: Optional[str], limit: int
) -> list[dict]:
    if user_id is None:
        return []
    stmt = (
        select(UserAnswer, Question)
        .join(Question, UserAnswer.question_id == Question.id)
        .where(UserAnswer.user_id == user_id, UserAnswer.is_correct.is_(False))
        .order_by(UserAnswer.created_at.desc())
        .limit(limit)
    )
    if subject:
        stmt = stmt.where(Question.subject == subject)
    rows = (await db.execute(stmt)).all()
    return [
        {
            "question_id": q.id,
            "year": q.year,
            "subject": q.subject.value if q.subject else None,
            "content_preview": (q.content or "")[:120],
            "user_answer": ua.user_answer,
            "correct_answer": q.answer,
            "answered_at": ua.created_at.isoformat() if ua.created_at else None,
        }
        for ua, q in rows
    ]


# ---------- 工具工厂：绑定 db + user_id ----------

def build_tools(db: AsyncSession, user_id: Optional[int]) -> list[StructuredTool]:
    """构建一组带 DB / 用户上下文的 LangChain 工具。Agent 会根据名字和描述自行调用。"""

    async def similar_questions_tool(query: str, subject: Optional[str] = None, top_k: int = 5) -> Any:
        return await _search_similar_questions(db, query, subject, top_k)

    async def user_notes_tool(query: str, top_k: int = 5) -> Any:
        return await _search_user_notes(db, user_id, query, top_k)

    async def question_official_tool(question_id: int) -> Any:
        return await _get_question_official(db, question_id)

    async def wrong_history_tool(subject: Optional[str] = None, limit: int = 10) -> Any:
        return await _get_user_wrong_history(db, user_id, subject, limit)

    return [
        StructuredTool.from_function(
            coroutine=similar_questions_tool,
            name="search_similar_questions",
            description=(
                "在 2009-2025 全部 408 真题库中做语义检索，找到和用户问题相关的同类真题及官方答案。"
                "适用场景：用户想看“同类型题目”“历年考法”“这个考点还怎么考”。"
                "返回题号、年份、官方答案、题干+解析片段与相似度分数。"
            ),
            args_schema=SimilarQuestionsArgs,
        ),
        StructuredTool.from_function(
            coroutine=user_notes_tool,
            name="search_user_notes",
            description=(
                "在当前用户自己上传的笔记中做语义检索。适用于用户问“我笔记里写过什么”“对比我笔记和标准答案”。"
                "未登录或未上传笔记时返回空列表。"
            ),
            args_schema=UserNotesArgs,
        ),
        StructuredTool.from_function(
            coroutine=question_official_tool,
            name="get_question_official",
            description=(
                "通过题目 ID 获取该题完整结构化信息：题干、选项、官方正确答案、官方解析。"
                "在讲解某道具体题目时**必须**先调用此工具拿到官方答案，作为讲解锚点，严禁臆造答案。"
            ),
            args_schema=QuestionOfficialArgs,
        ),
        StructuredTool.from_function(
            coroutine=wrong_history_tool,
            name="get_user_wrong_history",
            description=(
                "获取当前用户最近的错题列表（可按科目过滤）。用于薄弱点分析、个性化讲解、推荐复习。"
                "未登录时返回空列表。"
            ),
            args_schema=WrongHistoryArgs,
        ),
    ]
