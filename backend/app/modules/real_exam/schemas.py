from typing import Optional

from pydantic import BaseModel


class QuestionLite(BaseModel):
    year: int
    number: str
    subject: str
    type: str
    stem_preview: str
    has_image: bool = False
    needs_review: bool = False
    has_answer: bool = False


class QuestionFull(BaseModel):
    year: int
    number: str
    subject: str
    type: str
    stem: str
    options: dict = {}
    has_image: bool = False
    image_desc: Optional[str] = None
    images: list[str] = []  # 题目配图 URL 列表
    page_idx: Optional[int] = None
    score: Optional[int] = None
    correct_answer: Optional[str] = None
    reference_answer: Optional[str] = None
    explanation_hint: Optional[str] = None
    needs_review: bool = False
    review_reasons: list[str] = []


class YearSummary(BaseModel):
    year: int
    question_count: int
    answered_count: int
    subjects: dict[str, int]


class QuestionListResponse(BaseModel):
    total: int
    items: list[QuestionLite]
