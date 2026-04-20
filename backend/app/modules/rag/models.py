from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, DateTime, ForeignKey
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class KnowledgeDocument(Base):
    """知识文档（B站字幕、截图OCR文本等）"""
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    subject: Mapped[str] = mapped_column(String(10), nullable=True, index=True)   # ds/co/os/cn
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # bilibili / wiki / custom
    source_url: Mapped[str] = mapped_column(String(1000), nullable=True)  # B站视频链接等
    knowledge_point_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_points.id"), nullable=True, index=True
    )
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
    embedding = mapped_column(Vector(1024), nullable=True)  # bge-large-zh 维度
    timestamp_start: Mapped[int] = mapped_column(Integer, nullable=True)  # 视频起始秒
    timestamp_end: Mapped[int] = mapped_column(Integer, nullable=True)    # 视频结束秒
    image_url: Mapped[str] = mapped_column(String(1000), nullable=True)   # 关键帧截图URL
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)

    document = relationship("KnowledgeDocument", backref="chunks")
