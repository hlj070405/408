from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.exam.schemas import (
    StartExamRequest,
    StartExamResponse,
    ExamResponse,
)
from app.modules.exam.service import ExamService

router = APIRouter(prefix="/exam", tags=["套卷模拟"])


@router.post("/start", response_model=StartExamResponse, summary="开始套卷")
async def start_exam(
    req: StartExamRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await ExamService(db).start_exam(
        user_id=user_id,
        year=req.year,
        subject=req.subject,
        time_limit_minutes=req.time_limit_minutes,
    )


class SubmitExamBody(BaseModel):
    answers: dict[int, str]
    submitted_at: datetime | None = None  # 前端提交时间（UTC）


@router.post("/{exam_id}/submit", summary="提交试卷并判分")
async def submit_exam(
    exam_id: int,
    body: SubmitExamBody,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    result = await ExamService(db).submit_exam(exam_id, body.answers, body.submitted_at)
    if "error" in result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result["error"])
    return result


@router.get("/history", response_model=list[ExamResponse], summary="考试历史")
async def get_exam_history(
    limit: int = 10,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    exams = await ExamService(db).dao.list_user_exams(user_id, limit=limit)
    return [ExamResponse.model_validate(e) for e in exams]
