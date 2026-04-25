from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.track.dao import TrackDAO
from app.modules.track.schemas import (
    MasteryResponse,
    DashboardResponse,
    MasteryDetailRow,
    MasteryDetailResponse,
    SubjectStats,
    SubjectStatsDB,
    TrendPoint,
)


class TrackService:
    def __init__(self, db: AsyncSession):
        self.dao = TrackDAO(db)

    async def get_mastery_list(
        self, user_id: int, subject: Optional[str] = None
    ) -> list[MasteryResponse]:
        rows = await self.dao.get_mastery_by_user(user_id, subject)
        return [MasteryResponse.model_validate(r) for r in rows]

    async def update_mastery(self, user_id: int, kp_id: int, is_correct: bool):
        await self.dao.upsert_mastery(user_id, kp_id, is_correct)

    async def get_dashboard(self, user_id: int) -> DashboardResponse:
        total_time = await self.dao.get_total_study_time(user_id)
        subject_stats_rows = await self.dao.get_subject_stats(user_id)
        recent_wrong = await self.dao.get_recent_wrong_count(user_id, days=7)
        trend_rows = await self.dao.get_30day_trend(user_id)

        subjects = [SubjectStatsDB(**r).to_subject_stats() for r in subject_stats_rows]

        # 全科预估总分（取各科预估分的加权均值，简化：直接累加）
        total_score = sum(s.estimated_score for s in subjects)
        # 全部已做则显示总分预估，否则显示已做部分的加权预估
        total_questions = sum(s.total_questions for s in subjects)
        if total_questions == 0:
            estimated_score = None
        else:
            estimated_score = round(total_score, 1)

        return DashboardResponse(
            subjects=subjects,
            recent_wrong_count=recent_wrong,
            total_study_time_sec=total_time,
            estimated_score=estimated_score,
            total_questions=total_questions,
            total_correct=sum(s.correct_count for s in subjects),
            trend=[TrendPoint(**t) for t in trend_rows],
        )

    async def get_mastery_detail(
        self, user_id: int, subject: Optional[str] = None
    ) -> MasteryDetailResponse:
        rows = await self.dao.get_mastery_detail(user_id, subject)
        items = [MasteryDetailRow(**r) for r in rows]
        return MasteryDetailResponse(items=items, total=len(items))
