import httpx
import asyncio
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.http import get_http_client
from app.modules.rag.dao import RAGDAO
from app.modules.rag.schemas import (
    RAGQueryRequest,
    RAGQueryResponse,
    RAGChunkResult,
    DocumentImportRequest,
    DocumentImportResponse,
    ChunkCreateRequest,
)
from app.modules.rag.models import KnowledgeDocument, KnowledgeChunk

settings = get_settings()


class RAGService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dao = RAGDAO(db)

    # ---- Embedding ----

    async def _get_embedding(self, text: str, _max_retries: int = 5) -> list[float]:
        """调用阿里云百炼 DashScope Embedding API。
        text-embedding-v4 支持 dimensions 参数截断，
        保持 DB schema 的 1024 维不变。
        内置 429 重试逻辑，避免限流导致导入失败。
        """
        client = get_http_client()
        payload: dict = {
            "model": settings.DASHSCOPE_EMBEDDING_MODEL,
            "input": text,
            "dimensions": settings.DASHSCOPE_EMBEDDING_DIM,
        }
        for attempt in range(_max_retries):
            resp = await client.post(
                f"{settings.DASHSCOPE_BASE_URL}/embeddings",
                headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
                json=payload,
            )
            if resp.status_code == 429:
                wait = min(2 ** attempt, 30)
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["data"][0]["embedding"]
        resp.raise_for_status()
        return []  # unreachable

    async def _batch_embed(self, texts: list[str], concurrency: int = 3) -> list[list[float]]:
        """并发批量 embedding，上限 concurrency"""
        sem = asyncio.Semaphore(concurrency)

        async def _embed_one(text: str) -> list[float]:
            async with sem:
                return await self._get_embedding(text)

        tasks = [_embed_one(t) for t in texts]
        return await asyncio.gather(*tasks)

    # ---- RAG 查询 ----

    async def query(self, req: RAGQueryRequest) -> RAGQueryResponse:
        embedding = await self._get_embedding(req.query)
        rows = await self.dao.search_by_embedding(
            embedding=embedding,
            top_k=req.top_k,
            knowledge_point_id=req.knowledge_point_id,
            subject=req.subject,
            doc_type=req.doc_type,
            owner_user_id=req.owner_user_id,
            include_public=req.include_public,
        )
        results = [RAGChunkResult(**r) for r in rows]
        return RAGQueryResponse(
            results=results,
            query=req.query,
            total_found=len(results),
        )

    # ---- 文档导入（核心 RAG 能力）----
    # 用户上传真题解析、个人笔记、公开资料 → 自动切分 → 向量化 → 入库

    async def import_document(self, req: DocumentImportRequest) -> DocumentImportResponse:
        """将文档切分为 chunk 并生成向量存入知识库"""
        # 1. 创建文档记录
        doc = KnowledgeDocument(
            title=req.title,
            subject=req.subject,
            doc_type=req.doc_type,
            source_type=req.source_type,
            source_url=req.source_url or "",
            owner_user_id=req.owner_user_id,
            knowledge_point_id=req.knowledge_point_id,
            doc_metadata=req.doc_metadata,
        )
        doc = await self.dao.insert_document(doc)

        if not req.chunks:
            return DocumentImportResponse(
                document_id=doc.id,
                chunks_created=0,
                message="文档已创建，暂无内容块",
            )

        # 2. 并发生成 embedding（控制并发避免限流）
        texts = [c.content for c in req.chunks]
        embeddings = await self._batch_embed(texts, concurrency=8)

        # 3. 批量写入 chunks（一次 commit）
        chunks_to_add = []
        created = 0
        for chunk_req, embedding in zip(req.chunks, embeddings):
            chunk = KnowledgeChunk(
                document_id=doc.id,
                content=chunk_req.content,
                embedding=embedding,
                embedding_model=settings.DASHSCOPE_EMBEDDING_MODEL,
                timestamp_start=chunk_req.timestamp_start,
                timestamp_end=chunk_req.timestamp_end,
                image_url=chunk_req.image_url,
                chunk_index=chunk_req.chunk_index,
                chunk_metadata=chunk_req.chunk_metadata,
            )
            chunks_to_add.append(chunk)
            created += 1

        self.db.add_all(chunks_to_add)
        await self.db.commit()

        return DocumentImportResponse(
            document_id=doc.id,
            chunks_created=created,
            message=f"成功导入 {created} 个知识片段，已生成向量并建立 RAG 索引",
        )

    # ---- 智能切分（辅助导入）----

    @staticmethod
    def smart_chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """
        按段落切分文本，保持语义完整。
        简单实现：按换行段落切分，超过 chunk_size 的段落再按句子切分。
        """
        paragraphs = text.split("\n")
        chunks = []
        current = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) + 1 <= chunk_size:
                current += ("\n" if current else "") + para
            else:
                if current:
                    chunks.append(current)
                # 如果单个段落超过 chunk_size，按句子继续切
                while len(para) > chunk_size:
                    chunks.append(para[:chunk_size])
                    para = para[chunk_size - overlap:]
                current = para

        if current:
            chunks.append(current)
        return chunks

