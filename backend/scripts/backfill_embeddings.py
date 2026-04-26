"""一次性脚本：给所有 embedding 为 NULL 的 knowledge_chunks 补向量。

触发场景：之前用 --no-embedding 导入时只写了 chunks 但没生成 embedding。
本脚本会找出所有 embedding IS NULL 的 chunk，按 chunk.content 调 _batch_embed
批量生成向量并 UPDATE 回库。

用法：
    cd backend
    python -m scripts.backfill_embeddings
    python -m scripts.backfill_embeddings --concurrency 16
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=64,
                        help="每批 chunks 数量；并发 *_batch_embed* 内部还会再切")
    args = parser.parse_args()

    from sqlalchemy import select, update

    from app.core.config import get_settings
    from app.core.database import async_session
    import app.modules.auth.models  # noqa: F401  确保 metadata 完整
    import app.modules.quiz.models  # noqa: F401
    import app.modules.rag.models   # noqa: F401
    import app.modules.track.models  # noqa: F401
    import app.modules.notebook.models  # noqa: F401
    import app.modules.exam.models  # noqa: F401
    from app.modules.rag.models import KnowledgeChunk
    from app.modules.rag.service import RAGService

    settings = get_settings()

    async with async_session() as db:
        rag = RAGService(db)

        # 拉所有 embedding 为空的 chunks
        rows = (
            await db.execute(
                select(KnowledgeChunk.id, KnowledgeChunk.content)
                .where(KnowledgeChunk.embedding.is_(None))
                .order_by(KnowledgeChunk.id)
            )
        ).all()
        if not rows:
            print("[ok] 没有 embedding 缺失的 chunk，无需补全")
            return

        print(f"[info] 找到 {len(rows)} 个待补 chunks，并发={args.concurrency}")

        # 按 batch 走，避免单次 API 调用过大 + 失败重跑代价高
        total = len(rows)
        done = 0
        for i in range(0, total, args.batch_size):
            batch = rows[i : i + args.batch_size]
            ids = [r.id for r in batch]
            texts = [r.content for r in batch]

            embeddings = await rag._batch_embed(texts, concurrency=args.concurrency)

            # UPDATE 回库
            for chunk_id, emb in zip(ids, embeddings):
                if emb is None:
                    continue
                await db.execute(
                    update(KnowledgeChunk)
                    .where(KnowledgeChunk.id == chunk_id)
                    .values(
                        embedding=emb,
                        embedding_model=settings.DASHSCOPE_EMBEDDING_MODEL,
                    )
                )
            await db.commit()
            done += len(batch)
            print(f"[progress] {done}/{total}")

        print(f"[ok] 补全完成，新增 {done} 条 embedding")


if __name__ == "__main__":
    asyncio.run(main())
