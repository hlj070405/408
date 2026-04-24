"""只读校验：真题在 DB + RAG 的导入状态。

检查项：
  1. questions 表里 source=REAL_EXAM 的数量，按年份分布
  2. knowledge_documents 里 doc_type=real_exam_question 的数量
  3. knowledge_chunks 里对应 chunk 的数量 + 有 embedding 的数量
  4. Question.id ↔ chunk_metadata.question_id 对齐度
"""
import asyncio
import sys
from pathlib import Path

try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))


async def main():
    from sqlalchemy import select, func, text
    from app.core.database import async_session
    import app.modules.auth.models  # noqa: F401
    import app.modules.quiz.models  # noqa: F401
    import app.modules.rag.models   # noqa: F401
    from app.modules.quiz.models import Question, QuestionSource
    from app.modules.rag.models import (
        KnowledgeDocument, KnowledgeChunk, DOC_TYPE_REAL_EXAM
    )

    async with async_session() as db:
        # 1. questions 表
        total_q = (await db.execute(
            select(func.count(Question.id)).where(Question.source == QuestionSource.REAL_EXAM)
        )).scalar() or 0
        print(f"[questions] source=REAL_EXAM 共 {total_q} 条")

        by_year = (await db.execute(
            select(Question.year, func.count(Question.id))
            .where(Question.source == QuestionSource.REAL_EXAM)
            .group_by(Question.year).order_by(Question.year)
        )).all()
        for y, c in by_year:
            print(f"  {y}: {c}")

        # 2. knowledge_documents
        total_doc = (await db.execute(
            select(func.count(KnowledgeDocument.id))
            .where(KnowledgeDocument.doc_type == DOC_TYPE_REAL_EXAM)
        )).scalar() or 0
        print(f"\n[knowledge_documents] doc_type=real_exam_question 共 {total_doc} 条")

        # 3. knowledge_chunks (关联到真题 doc 的)
        total_chunks = (await db.execute(text(
            "SELECT COUNT(*) FROM knowledge_chunks c JOIN knowledge_documents d "
            "ON c.document_id = d.id WHERE d.doc_type = :dt"
        ), {"dt": DOC_TYPE_REAL_EXAM})).scalar() or 0
        embedded = (await db.execute(text(
            "SELECT COUNT(*) FROM knowledge_chunks c JOIN knowledge_documents d "
            "ON c.document_id = d.id WHERE d.doc_type = :dt AND c.embedding IS NOT NULL"
        ), {"dt": DOC_TYPE_REAL_EXAM})).scalar() or 0
        print(f"[knowledge_chunks] 真题 chunk 共 {total_chunks}, 已向量化 {embedded}")

        # 4. metadata 对齐度：chunk_metadata.question_id 是否都能对到 questions 表
        aligned = (await db.execute(text(
            "SELECT COUNT(*) FROM knowledge_chunks c "
            "JOIN knowledge_documents d ON c.document_id = d.id "
            "WHERE d.doc_type = :dt "
            "AND EXISTS (SELECT 1 FROM questions q "
            "  WHERE q.id = (c.chunk_metadata->>'question_id')::int)"
        ), {"dt": DOC_TYPE_REAL_EXAM})).scalar() or 0
        print(f"[对齐] chunk.question_id 能匹配到 questions 表的数量: {aligned} / {total_chunks}")

        # 5. embedding 模型分布
        model_dist = (await db.execute(text(
            "SELECT c.embedding_model, COUNT(*) FROM knowledge_chunks c "
            "JOIN knowledge_documents d ON c.document_id = d.id "
            "WHERE d.doc_type = :dt GROUP BY c.embedding_model"
        ), {"dt": DOC_TYPE_REAL_EXAM})).all()
        print(f"\n[embedding 模型分布]")
        for m, c in model_dist:
            print(f"  {m or '(NULL)'}: {c}")


if __name__ == "__main__":
    asyncio.run(main())
