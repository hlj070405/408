from typing import Optional, Sequence

from sqlalchemy import select, text, join
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rag.models import KnowledgeChunk, KnowledgeDocument


class RAGDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_by_embedding(
        self,
        embedding: list[float],
        top_k: int = 5,
        knowledge_point_id: Optional[int] = None,
        subject: Optional[str] = None,
    ) -> list[dict]:
        """基于向量相似度 + 知识点/科目过滤搜索知识片段"""
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        # 安全的 top_k 限制
        safe_top_k = min(max(int(top_k), 1), 100)

        params: dict = {"embedding": embedding_str, "top_k": safe_top_k}
        conditions = []

        if knowledge_point_id:
            conditions.append("kd.knowledge_point_id = :kp_id")
            params["kp_id"] = knowledge_point_id
        if subject:
            conditions.append("kd.subject = :subject")
            params["subject"] = subject

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        sql = text(f"""
            SELECT
                kc.id AS chunk_id,
                kc.content,
                kc.timestamp_start,
                kc.timestamp_end,
                kc.image_url,
                kd.title AS document_title,
                kd.source_url,
                kd.source_type,
                kd.knowledge_point_id,
                kp.code AS knowledge_point_code,
                kp.name AS knowledge_point_name,
                1 - (kc.embedding <=> :embedding) AS score
            FROM knowledge_chunks kc
            JOIN knowledge_documents kd ON kd.id = kc.document_id
            LEFT JOIN knowledge_points kp ON kp.id = kd.knowledge_point_id
            WHERE kc.embedding IS NOT NULL AND {where_clause}
            ORDER BY kc.embedding <=> :embedding
            LIMIT :top_k
        """)

        result = await self.db.execute(sql, params)
        rows = result.mappings().all()
        return [dict(r) for r in rows]

    async def get_documents(self, knowledge_point_id: Optional[int] = None) -> Sequence[KnowledgeDocument]:
        stmt = select(KnowledgeDocument)
        if knowledge_point_id:
            stmt = stmt.where(KnowledgeDocument.knowledge_point_id == knowledge_point_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def insert_chunk(self, chunk: KnowledgeChunk) -> KnowledgeChunk:
        self.db.add(chunk)
        await self.db.commit()
        await self.db.refresh(chunk)
        return chunk

    async def insert_document(self, doc: KnowledgeDocument) -> KnowledgeDocument:
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc
