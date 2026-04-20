from typing import Optional, Sequence

from sqlalchemy import select, func, Integer
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.track.models import UserKnowledgeMastery, StudySession
from app.modules.quiz.models import UserAnswer, Question, KnowledgePoint


class TrackDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ---- 知识点掌握度 ----

    async def get_mastery_by_user(
        self, user_id: int, subject: Optional[str] = None
    ) -> Sequence[UserKnowledgeMastery]:
        stmt = select(UserKnowledgeMastery).where(UserKnowledgeMastery.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def upsert_mastery(
        self, user_id: int, kp_id: int, is_correct: bool
    ) -> UserKnowledgeMastery:
        stmt = select(UserKnowledgeMastery).where(
            UserKnowledgeMastery.user_id == user_id,
            UserKnowledgeMastery.knowledge_point_id == kp_id,
        )
        result = await self.db.execute(stmt)
        mastery = result.scalar_one_or_none()

        if mastery is None:
            mastery = UserKnowledgeMastery(
                user_id=user_id,
                knowledge_point_id=kp_id,
                total_attempts=0,
                correct_count=0,
            )
            self.db.add(mastery)

        mastery.total_attempts += 1
        if is_correct:
            mastery.correct_count += 1
        mastery.mastery_level = mastery.correct_count / mastery.total_attempts

        await self.db.commit()
        await self.db.refresh(mastery)
        return mastery

    # ---- 按科目统计 ----

    async def get_subject_stats(self, user_id: int) -> list[dict]:
        """返回每门课的做题统计（含预估分）"""
        from app.modules.quiz.models import Subject as SubjectEnum

        stmt = (
            select(
                Question.subject,
                func.count(UserAnswer.id).label("total"),
                func.sum(func.cast(UserAnswer.is_correct, Integer)).label("correct"),
            )
            .join(Question, UserAnswer.question_id == Question.id)
            .where(UserAnswer.user_id == user_id)
            .group_by(Question.subject)
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        stats = []
        for r in rows:
            total = r.total or 0
            correct = r.correct or 0
            accuracy = correct / total if total > 0 else 0.0
            # 408 满分 150，简化预估：accuracy * 150
            estimated = round(accuracy * 150, 1)
            stats.append({
                "subject": r.subject,
                "total_questions": total,
                "correct_count": correct,
                "accuracy": round(accuracy, 3),
                "estimated_score": estimated,
            })
        return stats

    async def get_total_study_time(self, user_id: int) -> int:
        stmt = select(func.coalesce(func.sum(StudySession.duration_sec), 0)).where(
            StudySession.user_id == user_id
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def get_recent_wrong_count(self, user_id: int, days: int = 7) -> int:
        """最近 N 天错题数量"""
        from datetime import datetime, timedelta, timezone
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = select(func.count(UserAnswer.id)).where(
            UserAnswer.user_id == user_id,
            UserAnswer.is_correct == False,
            UserAnswer.created_at >= cutoff,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def get_30day_trend(self, user_id: int) -> list[dict]:
        """近30天每日做题趋势"""
        from datetime import datetime, timedelta, timezone
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        stmt = (
            select(
                func.date(UserAnswer.created_at).label("day"),
                func.count(UserAnswer.id).label("total"),
                func.sum(func.cast(UserAnswer.is_correct, Integer)).label("correct"),
            )
            .where(
                UserAnswer.user_id == user_id,
                UserAnswer.created_at >= cutoff,
            )
            .group_by(func.date(UserAnswer.created_at))
            .order_by(func.date(UserAnswer.created_at))
        )
        result = await self.db.execute(stmt)
        return [dict(r._mapping) for r in result.all()]
