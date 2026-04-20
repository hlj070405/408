from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.quiz.schemas import (
    QuestionDetail,
    QuestionListRequest,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    KnowledgePointResponse,
    WrongAnswerListResponse,
)
from app.modules.quiz.service import QuizService

router = APIRouter(prefix="/quiz", tags=["题库"])


@router.get("/knowledge-points", response_model=list[KnowledgePointResponse], summary="获取知识点树")
async def get_knowledge_tree(
    subject: Optional[str] = Query(None, description="科目: ds/co/os/cn"),
    db: AsyncSession = Depends(get_db),
):
    return await QuizService(db).get_knowledge_tree(subject)


@router.get("/questions", summary="题目列表（分页筛选）")
async def list_questions(
    subject: Optional[str] = Query(None),
    question_type: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    year: Optional[int] = Query(None),
    knowledge_point_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    req = QuestionListRequest(
        subject=subject, question_type=question_type, source=source,
        year=year, knowledge_point_id=knowledge_point_id,
        page=page, page_size=page_size,
    )
    return await QuizService(db).list_questions(req)


@router.get("/questions/{question_id}", response_model=QuestionDetail, summary="题目详情")
async def get_question_detail(
    question_id: int,
    db: AsyncSession = Depends(get_db),
):
    return await QuizService(db).get_question_detail(question_id)


@router.post("/submit", response_model=SubmitAnswerResponse, summary="提交答案")
async def submit_answer(
    req: SubmitAnswerRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await QuizService(db).submit_answer(user_id, req)


@router.get("/wrong-answers", summary="错题本")
async def get_wrong_answers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await QuizService(db).get_wrong_answers(user_id, page, page_size)
