from typing import Optional, Sequence

from sqlalchemy import select, func, Integer
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.track.models import UserKnowledgeMastery, UserQuestionNote, StudySession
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

    async def get_mastery_detail(
        self, user_id: int, subject: Optional[str] = None
    ) -> list[dict]:
        """按知识点维度返回真题掌握统计（含最新掌握摘要）。

        返回每行: {
            knowledge_point_id, knowledge_point_code, knowledge_point_name,
            subject, total_real_questions, attempted, correct, mastery_level,
            latest_note
        }
        """
        from app.modules.quiz.models import QuestionSource

        # 1. 每个知识点下的真题总数
        total_q_stmt = (
            select(
                KnowledgePoint.id.label("kp_id"),
                KnowledgePoint.code.label("kp_code"),
                KnowledgePoint.name.label("kp_name"),
                KnowledgePoint.subject.label("subject"),
                func.count(Question.id).label("total_real_questions"),
            )
            .join(Question, Question.knowledge_point_id == KnowledgePoint.id)
            .where(Question.source == QuestionSource.REAL_EXAM)
            .group_by(KnowledgePoint.id)
        )
        if subject:
            total_q_stmt = total_q_stmt.where(KnowledgePoint.subject == subject)
        result = await self.db.execute(total_q_stmt)
        kp_rows = result.all()

        if not kp_rows:
            return []

        kp_ids = [r.kp_id for r in kp_rows]

        # 2. 用户在这些知识点下的答题统计
        mastery_map: dict[int, dict] = {}
        if kp_ids:
            user_stmt = (
                select(
                    UserKnowledgeMastery.knowledge_point_id,
                    UserKnowledgeMastery.total_attempts,
                    UserKnowledgeMastery.correct_count,
                    UserKnowledgeMastery.mastery_level,
                )
                .where(
                    UserKnowledgeMastery.user_id == user_id,
                    UserKnowledgeMastery.knowledge_point_id.in_(kp_ids),
                )
            )
            result2 = await self.db.execute(user_stmt)
            for r in result2.all():
                mastery_map[r.knowledge_point_id] = {
                    "attempted": r.total_attempts,
                    "correct": r.correct_count,
                    "mastery_level": r.mastery_level,
                }

        # 3. 最新掌握摘要（每个知识点取最新一条 note，通过 question 关联）
        note_map: dict[int, str] = {}
        if kp_ids:
            # 子查询：每个 question_id 的最新 note
            latest_note_sub = (
                select(
                    UserQuestionNote.question_id,
                    func.max(UserQuestionNote.created_at).label("latest_at"),
                )
                .where(UserQuestionNote.user_id == user_id)
                .group_by(UserQuestionNote.question_id)
                .subquery()
            )
            # 关联 question → knowledge_point_id
            note_stmt = (
                select(
                    Question.knowledge_point_id,
                    UserQuestionNote.note,
                )
                .join(latest_note_sub, UserQuestionNote.question_id == latest_note_sub.c.question_id)
                .join(Question, UserQuestionNote.question_id == Question.id)
                .where(
                    UserQuestionNote.user_id == user_id,
                    Question.knowledge_point_id.in_(kp_ids),
                    UserQuestionNote.created_at == latest_note_sub.c.latest_at,
                )
            )
            result3 = await self.db.execute(note_stmt)
            for r in result3.all():
                # 同一知识点可能有多条 note（不同题目），取最后一条覆盖
                note_map[r.knowledge_point_id] = r.note

        # 4. 组装
        out = []
        for r in kp_rows:
            m = mastery_map.get(r.kp_id, {})
            out.append({
                "knowledge_point_id": r.kp_id,
                "knowledge_point_code": r.kp_code,
                "knowledge_point_name": r.kp_name,
                "subject": r.subject.value if r.subject else None,
                "total_real_questions": r.total_real_questions,
                "attempted": m.get("attempted", 0),
                "correct": m.get("correct", 0),
                "mastery_level": m.get("mastery_level", 0.0),
                "latest_note": note_map.get(r.kp_id),
            })
        return out
