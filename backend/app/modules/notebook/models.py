from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserNotebook(Base):
    """用户个人笔记元数据。

    设计说明：
    - 向量化分片**不再独立存表**，统一进 `knowledge_documents / knowledge_chunks`
      （doc_type=user_note, owner_user_id=<uid>，便于和公共真题库复用同一套 RAG 召回）
    - 本表只负责笔记的「元信息 + 原文备份」，供用户翻阅/删除/更新
    - `knowledge_document_id` 指向对应的 RAG 文档（软关联，删笔记时连带删 doc）
    """
    __tablename__ = "user_notebooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)  # markdown / text / pdf / image
    file_name: Mapped[str] = mapped_column(String(500), nullable=True)
    file_url: Mapped[str] = mapped_column(String(1000), nullable=True)  # 对象存储 URL（后续接入 OSS 用）
    raw_text: Mapped[str] = mapped_column(Text, nullable=True)  # 抽取后的原文
    char_count: Mapped[int] = mapped_column(Integer, nullable=True)
    knowledge_document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_documents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
