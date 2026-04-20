from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.quiz.models import Question, KnowledgePoint, UserAnswer


class QuizDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ---- KnowledgePoint ----

    async def get_knowledge_tree(self, subject: Optional[str] = None) -> Sequence[KnowledgePoint]:
        stmt = select(KnowledgePoint).order_by(KnowledgePoint.sort_order)
        if subject:
            stmt = stmt.where(KnowledgePoint.subject == subject)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_knowledge_point(self, kp_id: int) -> Optional[KnowledgePoint]:
        result = await self.db.execute(select(KnowledgePoint).where(KnowledgePoint.id == kp_id))
        return result.scalar_one_or_none()

    # ---- Question ----

    async def list_questions(
        self,
        subject: Optional[str] = None,
        question_type: Optional[str] = None,
        source: Optional[str] = None,
        year: Optional[int] = None,
        knowledge_point_id: Optional[int] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Question], int]:
        stmt = select(Question)
        count_stmt = select(func.count(Question.id))

        for s, col in [
            (subject, Question.subject),
            (question_type, Question.question_type),
            (source, Question.source),
        ]:
            if s:
                stmt = stmt.where(col == s)
                count_stmt = count_stmt.where(col == s)

        if year:
            stmt = stmt.where(Question.year == year)
            count_stmt = count_stmt.where(Question.year == year)
        if knowledge_point_id:
            stmt = stmt.where(Question.knowledge_point_id == knowledge_point_id)
            count_stmt = count_stmt.where(Question.knowledge_point_id == knowledge_point_id)

        total = (await self.db.execute(count_stmt)).scalar() or 0
        stmt = stmt.order_by(Question.id).offset(offset).limit(limit)
        rows = (await self.db.execute(stmt)).scalars().all()
        return rows, total

    async def get_question(self, question_id: int) -> Optional[Question]:
        result = await self.db.execute(select(Question).where(Question.id == question_id))
        return result.scalar_one_or_none()

    # ---- UserAnswer ----

    async def create_user_answer(self, answer: UserAnswer) -> UserAnswer:
        self.db.add(answer)
        await self.db.commit()
        await self.db.refresh(answer)
        return answer

    async def get_wrong_answers(self, user_id: int, offset: int = 0, limit: int = 20) -> tuple:
        """
        返回用户错题列表，带题目信息。
        返回 (list[dict], total)
        """
        from sqlalchemy import select, func
        from sqlalchemy.orm import selectinload

        # 子查询：每个题目的错题记录
        wrong_sub = (
            select(UserAnswer.id, UserAnswer.question_id)
            .where(UserAnswer.user_id == user_id, UserAnswer.is_correct == False)
            .subquery()
        )

        count_stmt = select(func.count()).select_from(wrong_sub)
        total = (await self.db.execute(count_stmt)).scalar() or 0

        stmt = (
            select(UserAnswer, Question)
            .join(Question, UserAnswer.question_id == Question.id)
            .where(UserAnswer.user_id == user_id, UserAnswer.is_correct == False)
            .order_by(UserAnswer.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        items = [
            {
                "answer_id": ua.id,
                "question_id": ua.question_id,
                "subject": q.subject,
                "question_type": q.question_type,
                "content": q.content,
                "difficulty": q.difficulty,
                "user_answer": ua.user_answer,
                "correct_answer": q.answer,
                "created_at": ua.created_at,
            }
            for ua, q in rows
        ]
        return items, total
