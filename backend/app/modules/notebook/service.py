"""用户笔记空间 service。

核心流程（upload）：
  文件字节 → extractor.extract_from_bytes → smart_chunk_text
    → RAGService 批量 embedding → 写 knowledge_documents + knowledge_chunks
    → 回填 UserNotebook.knowledge_document_id
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.notebook.dao import NotebookDAO
from app.modules.notebook.extractor import (
    ExtractionEmptyError,
    UnsupportedNoteType,
    extract_from_bytes,
)
from app.modules.notebook.models import UserNotebook
from app.modules.notebook.schemas import NotebookListItem, NotebookUploadResponse
from app.modules.rag.models import DOC_TYPE_USER_NOTE, KnowledgeChunk, KnowledgeDocument
from app.modules.rag.service import RAGService

settings = get_settings()

# 单笔记原文 safety cap：防用户误传巨大文件打爆 DB / embedding 配额
MAX_CHARS = 200_000  # ~20 万字


class NotebookService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dao = NotebookDAO(db)
        self.rag = RAGService(db)

    async def upload_file(
        self,
        *,
        user_id: int,
        title: str,
        filename: str,
        content_type: Optional[str],
        data: bytes,
    ) -> NotebookUploadResponse:
        # 1) 抽取文本
        file_type, raw_text = extract_from_bytes(data, filename, content_type)
        if len(raw_text) > MAX_CHARS:
            raw_text = raw_text[:MAX_CHARS]

        # 2) 先建 UserNotebook（没有 knowledge_document_id）
        notebook = UserNotebook(
            user_id=user_id,
            title=title or filename,
            file_type=file_type,
            file_name=filename,
            raw_text=raw_text,
            char_count=len(raw_text),
        )
        notebook = await self.dao.create_notebook(notebook)

        # 3) 创建 KnowledgeDocument（doc_type=user_note, 私有）
        doc = KnowledgeDocument(
            title=title or filename,
            subject=None,
            doc_type=DOC_TYPE_USER_NOTE,
            source_type=file_type,  # markdown / text / pdf
            source_url="",
            owner_user_id=user_id,
            knowledge_point_id=None,
            doc_metadata={
                "notebook_id": notebook.id,
                "file_name": filename,
                "char_count": len(raw_text),
            },
        )
        doc = await self.rag.dao.insert_document(doc)

        # 4) 切块 + 批量 embedding（复用 RAGService）
        chunks_text = RAGService.smart_chunk_text(raw_text, chunk_size=500, overlap=50)
        if chunks_text:
            embeddings = await self.rag._batch_embed(chunks_text, concurrency=8)
            chunk_objs = [
                KnowledgeChunk(
                    document_id=doc.id,
                    content=text,
                    embedding=emb,
                    embedding_model=settings.SILICONFLOW_EMBEDDING_MODEL,
                    chunk_index=i,
                    chunk_metadata={
                        "notebook_id": notebook.id,
                        "chunk_index": i,
                    },
                )
                for i, (text, emb) in enumerate(zip(chunks_text, embeddings))
            ]
            self.db.add_all(chunk_objs)

        # 5) 回填 knowledge_document_id
        notebook.knowledge_document_id = doc.id
        await self.db.commit()
        await self.db.refresh(notebook)

        return NotebookUploadResponse(
            id=notebook.id,
            title=notebook.title,
            file_type=notebook.file_type,
            file_name=notebook.file_name,
            char_count=notebook.char_count,
            knowledge_document_id=doc.id,
            chunks_created=len(chunks_text),
            created_at=notebook.created_at,
        )

    async def list_notebooks(self, user_id: int) -> list[NotebookListItem]:
        rows = await self.dao.list_by_user(user_id)
        return [NotebookListItem.model_validate(r) for r in rows]

    async def delete_notebook(self, user_id: int, notebook_id: int) -> bool:
        nb = await self.dao.get_notebook(user_id, notebook_id)
        if nb is None:
            return False
        # 同步删关联的 RAG 文档（chunks 走 document FK 的 ondelete 由 SQL 手动删）
        if nb.knowledge_document_id:
            from sqlalchemy import text
            await self.db.execute(
                text("DELETE FROM knowledge_chunks WHERE document_id = :did"),
                {"did": nb.knowledge_document_id},
            )
            await self.db.execute(
                text("DELETE FROM knowledge_documents WHERE id = :did"),
                {"did": nb.knowledge_document_id},
            )
        await self.dao.delete(nb)
        return True


__all__ = [
    "NotebookService",
    "UnsupportedNoteType",
    "ExtractionEmptyError",
]
