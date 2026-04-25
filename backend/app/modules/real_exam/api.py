"""真题 API：直接读 JSON 文件，不依赖数据库。

MVP 阶段用于尽快把 17 年真题展示出来，答案 sidecar 未录入时 correct_answer 为空。
"""
from fastapi import APIRouter, HTTPException, Query

from app.core.images import build_image_urls
from app.modules.real_exam import loader
from app.modules.real_exam.schemas import (
    QuestionFull,
    QuestionLite,
    QuestionListResponse,
    YearSummary,
)

router = APIRouter(prefix="/real-exam", tags=["真题 (MVP 直读 JSON)"])


def _to_lite(q: dict) -> QuestionLite:
    stem = q.get("stem", "")
    preview = stem if len(stem) <= 80 else stem[:80] + "…"
    return QuestionLite(
        year=q["year"],
        number=q["number"],
        subject=q.get("subject", ""),
        type=q.get("type", ""),
        stem_preview=preview,
        has_image=bool(q.get("has_image")),
        needs_review=bool(q.get("needs_review")),
        has_answer=bool(q.get("correct_answer")),
    )


@router.get("/years", response_model=list[YearSummary], summary="年份列表与统计")
async def list_years():
    return loader.year_summary()


@router.get("/questions", response_model=QuestionListResponse, summary="筛选题目列表")
async def list_questions(
    year: int | None = Query(None, ge=2000, le=2100),
    subject: str | None = Query(None, pattern="^(ds|co|os|cn)$"),
    type: str | None = Query(None, alias="type"),
    needs_review: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    items = loader.filter_questions(
        year=year, subject=subject, qtype=type, needs_review=needs_review
    )
    total = len(items)
    start = (page - 1) * page_size
    sliced = items[start : start + page_size]
    return QuestionListResponse(
        total=total,
        items=[_to_lite(q) for q in sliced],
    )


@router.get("/questions/{year}/{number}", response_model=QuestionFull, summary="单题详情")
async def get_question(year: int, number: str):
    q = loader.get_question(year, number)
    if not q:
        raise HTTPException(status_code=404, detail=f"题目不存在: {year}-{number}")
    return QuestionFull(
        year=q["year"],
        number=q["number"],
        subject=q.get("subject", ""),
        type=q.get("type", ""),
        stem=q.get("stem", ""),
        options=q.get("options") or {},
        has_image=bool(q.get("has_image")),
        image_desc=q.get("image_desc"),
        images=build_image_urls(year, number),
        page_idx=q.get("page_idx"),
        score=q.get("score"),
        correct_answer=q.get("correct_answer"),
        reference_answer=q.get("reference_answer"),
        explanation_hint=q.get("explanation_hint"),
        needs_review=bool(q.get("needs_review")),
        review_reasons=q.get("review_reasons") or [],
    )


@router.post("/reload", summary="重新加载 JSON（开发用）")
async def reload_data():
    return loader.reload()
