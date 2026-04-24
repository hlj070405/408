from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.quiz.dao import QuizDAO
from app.modules.quiz.models import UserAnswer
from app.modules.quiz.schemas import (
    QuestionDetail,
    QuestionBrief,
    QuestionListRequest,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    KnowledgePointResponse,
    WrongAnswerBrief,
    WrongAnswerListResponse,
)
from app.modules.track.dao import TrackDAO


class QuizService:
    def __init__(self, db: AsyncSession):
        self.dao = QuizDAO(db)
        self.track_dao = TrackDAO(db)

    async def get_knowledge_tree(self, subject: str | None = None) -> list[KnowledgePointResponse]:
        rows = await self.dao.get_knowledge_tree(subject)
        return [KnowledgePointResponse.model_validate(r) for r in rows]

    async def list_questions(self, req: QuestionListRequest) -> dict:
        offset = (req.page - 1) * req.page_size
        rows, total = await self.dao.list_questions(
            subject=req.subject,
            question_type=req.question_type,
            source=req.source,
            year=req.year,
            knowledge_point_id=req.knowledge_point_id,
            offset=offset,
            limit=req.page_size,
        )
        return {
            "items": [QuestionBrief.model_validate(r) for r in rows],
            "total": total,
            "page": req.page,
            "page_size": req.page_size,
        }

    async def get_question_detail(self, question_id: int) -> QuestionDetail:
        q = await self.dao.get_question(question_id)
        if not q:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")
        return QuestionDetail.model_validate(q)

    async def submit_answer(self, user_id: int, req: SubmitAnswerRequest) -> SubmitAnswerResponse:
        q = await self.dao.get_question(req.question_id)
        if not q:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="题目不存在")

        is_correct = req.user_answer.strip().upper() == q.answer.strip().upper()

        record = UserAnswer(
            user_id=user_id,
            question_id=req.question_id,
            user_answer=req.user_answer,
            is_correct=is_correct,
            time_spent_sec=req.time_spent_sec,
        )
        await self.dao.create_user_answer(record)

        # 更新知识点掌握度
        if q.knowledge_point_id:
            await self.track_dao.upsert_mastery(user_id, q.knowledge_point_id, is_correct)

        # 答对记积分（失败不影响主流程）
        if is_correct:
            try:
                await self.points.award(user_id, 2, f"答对题目 #{req.question_id}")
            except Exception:
                pass

        return SubmitAnswerResponse(
            is_correct=is_correct,
            correct_answer=q.answer,
            explanation=q.explanation,
        )

    async def get_wrong_answers(self, user_id: int, page: int = 1, page_size: int = 20) -> WrongAnswerListResponse:
        offset = (page - 1) * page_size
        items, total = await self.dao.get_wrong_answers(user_id, offset, page_size)
        return WrongAnswerListResponse(
            items=[WrongAnswerBrief(**item) for item in items],
            total=total,
        )
