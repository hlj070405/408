from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel


class MasteryResponse(BaseModel):
    knowledge_point_id: int
    knowledge_point_name: str = ""
    subject: Optional[str] = None
    total_attempts: int
    correct_count: int
    mastery_level: float
    last_practiced_at: Optional[datetime]

    model_config = {"from_attributes": True}


class SubjectStatsDB(BaseModel):
    subject: str
    total_questions: int
    correct_count: int
    accuracy: float
    estimated_score: float

    def to_subject_stats(self) -> "SubjectStats":
        return SubjectStats(
            subject=self.subject,
            total_questions=self.total_questions,
            correct_count=self.correct_count,
            accuracy=self.accuracy,
            mastery_avg=self.accuracy,
            estimated_score=self.estimated_score,
        )


class SubjectStats(BaseModel):
    subject: str
    total_questions: int
    correct_count: int
    accuracy: float
    mastery_avg: float
    estimated_score: float


class TrendPoint(BaseModel):
    day: date
    total: int
    correct: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total > 0 else 0.0


class DashboardResponse(BaseModel):
    subjects: list[SubjectStats]
    recent_wrong_count: int
    total_study_time_sec: int
    estimated_score: Optional[float] = None
    total_questions: int = 0
    total_correct: int = 0
    trend: list[TrendPoint] = []


class MasteryDetailRow(BaseModel):
    """按知识点维度的真题掌握统计"""
    knowledge_point_id: int
    knowledge_point_code: str
    knowledge_point_name: str
    subject: Optional[str] = None
    total_real_questions: int
    attempted: int
    correct: int
    mastery_level: float
    latest_note: Optional[str] = None


class MasteryDetailResponse(BaseModel):
    items: list[MasteryDetailRow]
    total: int
