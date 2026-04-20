from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.rag.schemas import (
    RAGQueryRequest,
    RAGQueryResponse,
    DocumentImportRequest,
    DocumentImportResponse,
    RAGChunkResult,
)
from app.modules.rag.service import RAGService

router = APIRouter(prefix="/rag", tags=["知识库 (RAG)"])


@router.post("/search", response_model=RAGQueryResponse, summary="RAG 语义检索（核心）")
async def rag_search(
    req: RAGQueryRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    基于向量相似度从知识库中检索相关内容。
    支持按科目/知识点过滤，返回题目解析、用户笔记等参考来源。
    这是 AI 答疑的 RAG 召回层 —— AI 回答的质量直接取决于这里召回的内容质量。
    """
    return await RAGService(db).query(req)


@router.post(
    "/documents",
    response_model=DocumentImportResponse,
    summary="导入知识文档（自动切分 + 向量化）",
)
async def import_document(
    req: DocumentImportRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    上传知识文档（真题解析/自己的笔记/公开课字幕等），
    自动切分为语义完整的片段、生成向量，建立 RAG 索引。
    典型用法：
    - 导入真题解析文本 → 按题目切分 → 用户问相关问题时自动召回
    - 导入个人笔记 → 按知识点对齐 → 刷题时精准关联
    """
    service = RAGService(db)
    result = await service.import_document(req)
    return result


@router.get(
    "/documents",
    response_model=list[dict],
    summary="列出已导入的知识文档",
)
async def list_documents(
    knowledge_point_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    service = RAGService(db)
    docs = await service.dao.get_documents(knowledge_point_id=knowledge_point_id)
    return [
        {
            "id": d.id,
            "title": d.title,
            "source_type": d.source_type,
            "source_url": d.source_url,
            "knowledge_point_id": d.knowledge_point_id,
            "created_at": d.created_at,
        }
        for d in docs
    ]


@router.get(
    "/chunk-preview",
    response_model=list[dict],
    summary="文本预览切分结果（不入库）",
)
async def chunk_preview(
    text: str,
    chunk_size: int = 500,
):
    """上传一段文本，预览智能切分后的结果，用于决定导入参数"""
    chunks = RAGService.smart_chunk_text(text, chunk_size=chunk_size)
    return [{"index": i, "content": c, "length": len(c)} for i, c in enumerate(chunks)]
