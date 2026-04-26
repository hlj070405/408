import enum
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, Enum, ForeignKey, DateTime, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Subject(str, enum.Enum):
    DS = "ds"       # 数据结构
    CO = "co"       # 计算机组成原理
    OS = "os"       # 操作系统
    CN = "cn"       # 计算机网络


class QuestionType(str, enum.Enum):
    SINGLE_CHOICE = "single_choice"     # 单选题
    MULTI_CHOICE = "multi_choice"       # 多选题
    FILL_BLANK = "fill_blank"           # 填空题
    SHORT_ANSWER = "short_answer"       # 简答题
    ALGORITHM = "algorithm"             # 算法设计题
    COMPREHENSIVE = "comprehensive"     # 综合应用题（大题，41-47），可能含算法/简答/分析等多种子问


class QuestionSource(str, enum.Enum):
    REAL_EXAM = "real_exam"             # 历年真题
    MOCK = "mock"                       # 模拟题（同类型起配真题以降低过拟合）
    COMMUNITY = "community"             # 社区贡献


class KnowledgePoint(Base):
    """知识点节点（v2 架构下主要作为用户个人思维导图的标签）"""
    __tablename__ = "knowledge_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject: Mapped[Subject] = mapped_column(Enum(Subject), nullable=False, index=True)
    parent_id: Mapped[int] = mapped_column(Integer, ForeignKey("knowledge_points.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # e.g. "ds.2.3" 数据结构第2章第3节
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    parent = relationship("KnowledgePoint", remote_side="KnowledgePoint.id", backref="children")


class Question(Base):
    """题目"""
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject: Mapped[Subject] = mapped_column(Enum(Subject), nullable=False, index=True)
    question_type: Mapped[QuestionType] = mapped_column(Enum(QuestionType), nullable=False, index=True)
    source: Mapped[QuestionSource] = mapped_column(Enum(QuestionSource), nullable=False, index=True)
    year: Mapped[int] = mapped_column(Integer, nullable=True, index=True)  # 真题年份
    number: Mapped[str] = mapped_column(String(10), nullable=True, index=True)  # 试卷题号 e.g. "05"

    content: Mapped[str] = mapped_column(Text, nullable=False)              # 题干（支持 Markdown/LaTeX）
    options: Mapped[dict] = mapped_column(JSON, nullable=True)              # 选项 {"A": "...", "B": "..."}
    answer: Mapped[str] = mapped_column(Text, nullable=False)               # 正确答案
    explanation: Mapped[str] = mapped_column(Text, nullable=True)           # 解析
    difficulty: Mapped[float] = mapped_column(Float, default=0.5)           # 难度 0~1
    score: Mapped[int] = mapped_column(Integer, default=2)                  # 分值

    knowledge_point_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_points.id"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    knowledge_point = relationship("KnowledgePoint", backref="questions")


class UserAnswer(Base):
    """用户作答记录"""
    __tablename__ = "user_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    user_answer: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(nullable=False)
    time_spent_sec: Mapped[int] = mapped_column(Integer, nullable=True)     # 答题耗时（秒）
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    question = relationship("Question", backref="user_answers")
