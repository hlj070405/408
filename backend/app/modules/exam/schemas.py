from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StartExamRequest(BaseModel):
    year: Optional[int] = None          # 指定真题年份，留空=模拟卷
    subject: Optional[str] = None      # 指定科目，留空=全科套卷
    question_count: int = 47            # 题目数量，默认 47（408 真题标准题量）
    time_limit_minutes: int = 180


class ExamResponse(BaseModel):
    id: int
    title: str
    year: Optional[int]
    subject: Optional[str]
    time_limit_minutes: int
    is_completed: bool
    started_at: Optional[datetime]
    submitted_at: Optional[datetime]
    total_score: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ExamQuestionItem(BaseModel):
    question_id: int
    order: int
    score: int


class StartExamResponse(BaseModel):
    exam_id: int
    title: str
    questions: list[ExamQuestionItem]
    total_questions: int
    time_limit_minutes: int
