from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, DateTime, ForeignKey, JSON
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# doc_type 值域（字符串常量，避免枚举迁移成本）
DOC_TYPE_REAL_EXAM = "real_exam_question"   # 官方真题+解析（公共）
DOC_TYPE_USER_NOTE = "user_note"            # 用户上传笔记（私有）
DOC_TYPE_MASTERY_NOTE = "user_mastery_note" # 用户题目掌握摘要（私有，自动生成）
DOC_TYPE_WIKI = "wiki"                      # 公开资料（预留）
DOC_TYPE_CUSTOM = "custom"


class KnowledgeDocument(Base):
    """知识文档。

    - owner_user_id=NULL 表示公共内容（真题/wiki），所有用户可见
    - owner_user_id 非空表示私有内容（用户笔记），仅该用户可见
    - doc_type 区分内容类别，决定 RAG 召回时的路由
    """
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    subject: Mapped[str] = mapped_column(String(10), nullable=True, index=True)   # ds/co/os/cn
    doc_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True, default=DOC_TYPE_CUSTOM)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # bilibili / wiki / pdf / md ...
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)

    owner_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    knowledge_point_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_points.id"), nullable=True, index=True
    )
    # 结构化元数据：真题用于存 {year, number, question_id}，笔记可存页码等
    doc_metadata: Mapped[dict] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class KnowledgeChunk(Base):
    """知识文档的向量化分片"""
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_documents.id"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(Vector(1024), nullable=True)  # 1024d（Qwen3-Embedding-8B MRL 截断）
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=True, index=True)  # 生成该向量的模型名，便于未来增量重灌
    timestamp_start: Mapped[int] = mapped_column(Integer, nullable=True)  # 视频起始秒（预留）
    timestamp_end: Mapped[int] = mapped_column(Integer, nullable=True)
    image_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    # chunk 级元数据：真题存 {year, number, question_id, subject, answer}
    chunk_metadata: Mapped[dict] = mapped_column(JSON, nullable=True)

    document = relationship("KnowledgeDocument", backref="chunks")
