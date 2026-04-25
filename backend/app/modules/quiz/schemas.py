from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class KnowledgePointResponse(BaseModel):
    id: int
    subject: str
    parent_id: Optional[int]
    code: str
    name: str
    description: Optional[str]
    sort_order: int

    model_config = {"from_attributes": True}


class QuestionBrief(BaseModel):
    id: int
    subject: str
    question_type: str
    source: str
    year: Optional[int]
    number: Optional[str] = None
    content: str
    difficulty: float
    score: int
    knowledge_point_id: Optional[int]

    model_config = {"from_attributes": True}


class QuestionDetail(QuestionBrief):
    options: Optional[dict]
    answer: str
    explanation: Optional[str]
    created_at: datetime
    knowledge_point_name: Optional[str] = None
    knowledge_point_code: Optional[str] = None
    images: list[str] = []  # 题目配图 URL 列表


class SubmitAnswerRequest(BaseModel):
    question_id: int
    user_answer: str
    time_spent_sec: Optional[int] = None


class SubmitAnswerResponse(BaseModel):
    is_correct: bool
    correct_answer: str
    explanation: Optional[str]


class QuestionListRequest(BaseModel):
    subject: Optional[str] = None
    question_type: Optional[str] = None
    source: Optional[str] = None
    year: Optional[int] = None
    knowledge_point_id: Optional[int] = None
    page: int = 1
    page_size: int = 20


class WrongAnswerBrief(BaseModel):
    """错题简要信息"""
    answer_id: int
    question_id: int
    subject: str
    question_type: str
    content: str
    difficulty: float
    user_answer: str
    correct_answer: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WrongAnswerListResponse(BaseModel):
    items: list[WrongAnswerBrief]
    total: int
    grouped_by_kp: dict[int, list[WrongAnswerBrief]] = {}
