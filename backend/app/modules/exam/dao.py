from datetime import datetime
from typing import Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.exam.models import Exam
from app.modules.quiz.models import Question


class ExamDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_exam(self, exam: Exam) -> Exam:
        self.db.add(exam)
        await self.db.commit()
        await self.db.refresh(exam)
        return exam

    async def get_exam(self, exam_id: int) -> Optional[Exam]:
        result = await self.db.execute(select(Exam).where(Exam.id == exam_id))
        return result.scalar_one_or_none()

    async def update_score(self, exam_id: int, total_score: int) -> Exam:
        exam = await self.get_exam(exam_id)
        if exam:
            exam.total_score = total_score
            exam.is_completed = True
            exam.submitted_at = datetime.now()
            await self.db.commit()
            await self.db.refresh(exam)
        return exam

    async def list_user_exams(self, user_id: int, limit: int = 10) -> list[Exam]:
        stmt = (
            select(Exam)
            .where(Exam.user_id == user_id)
            .order_by(Exam.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_questions_for_exam(
        self,
        year: Optional[int] = None,
        subject: Optional[str] = None,
        limit: int = 47,
    ) -> list[Question]:
        """获取套卷题目：按年份→科目→题型排序，优先真题"""
        stmt = select(Question)
        if year:
            stmt = stmt.where(Question.year == year)
        if subject:
            stmt = stmt.where(Question.subject == subject)

        stmt = stmt.order_by(
            Question.year.desc().nullslast(),
            Question.subject,
            Question.question_type,
        ).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())
