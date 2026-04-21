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
        doc_type: Optional[str] = None,
        owner_user_id: Optional[int] = None,
        include_public: bool = True,
    ) -> list[dict]:
        """基于向量相似度 + 多维过滤搜索知识片段。

        Scope 语义：
        - owner_user_id=None, include_public=True  -> 仅公共（真题/wiki）
        - owner_user_id=<uid>, include_public=True -> 公共 + 该用户私有
        - owner_user_id=<uid>, include_public=False -> 仅该用户私有
        """
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        safe_top_k = min(max(int(top_k), 1), 100)

        params: dict = {"embedding": embedding_str, "top_k": safe_top_k}
        conditions = []

        if knowledge_point_id:
            conditions.append("kd.knowledge_point_id = :kp_id")
            params["kp_id"] = knowledge_point_id
        if subject:
            conditions.append("kd.subject = :subject")
            params["subject"] = subject
        if doc_type:
            conditions.append("kd.doc_type = :doc_type")
            params["doc_type"] = doc_type

        # owner scope
        if owner_user_id is not None and include_public:
            conditions.append("(kd.owner_user_id IS NULL OR kd.owner_user_id = :owner_uid)")
            params["owner_uid"] = owner_user_id
        elif owner_user_id is not None and not include_public:
            conditions.append("kd.owner_user_id = :owner_uid")
            params["owner_uid"] = owner_user_id
        elif owner_user_id is None and include_public:
            conditions.append("kd.owner_user_id IS NULL")
        # else: 无过滤

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        sql = text(f"""
            SELECT
                kc.id AS chunk_id,
                kc.content,
                kc.timestamp_start,
                kc.timestamp_end,
                kc.image_url,
                kc.chunk_metadata,
                kd.id AS document_id,
                kd.title AS document_title,
                kd.source_url,
                kd.source_type,
                kd.doc_type,
                kd.owner_user_id,
                kd.doc_metadata,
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
