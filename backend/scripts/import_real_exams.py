"""
导入 2009-2025 全部 408 真题 + 官方解析 到数据库，并同步灌入 RAG 向量库。

⚠️ 当前状态（2026-04-24 校验）：
   全部 17 年 × 40 题 = 680 道真题已导入完成，embedding 100% 覆盖，
   chunk.chunk_metadata.question_id ↔ questions.id 完全对齐。
   常规开发不需要重跑此脚本；以下情况才需要：
     - 数据库 reset / 换环境重建
     - 新增年份的真题 JSON
     - 切换 embedding 模型后重灌（需 --reset）
   校验脚本：python -m scripts.check_real_exam_db

双写策略：
  1. `questions` 表：结构化字段，供 SQL 筛选/套卷/筛题（US-3.2、US-3.3）
  2. `knowledge_documents` + `knowledge_chunks`：合并文本 + 向量，供 RAG 语义召回
     - doc_type=real_exam_question
     - owner_user_id=NULL（公共内容）
     - doc_metadata={"year","number","question_id","subject","answer"}
     - 每题 1 doc + 1 chunk（当前策略；后续若解析过长再切分）

用法：
  cd backend
  python -m scripts.import_real_exams                 # 导入全部年份（已存在会跳过）
  python -m scripts.import_real_exams --years 2023 2024
  python -m scripts.import_real_exams --no-embedding  # 只写 Question 表，不灌 RAG（调试用）
  python -m scripts.import_real_exams --reset         # 重置所有真题（慎用）
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))


DATA_DIR = Path(__file__).parent.parent / "data"
QUESTIONS_DIR = DATA_DIR / "questions_raw"
EXPLANATIONS_DIR = DATA_DIR / "explanations_raw"


def load_year(year: int) -> list[dict]:
    """合并一个年份的题目 + 解析，返回 merged 题目列表"""
    q_path = QUESTIONS_DIR / f"{year}_questions_cascade.json"
    e_path = EXPLANATIONS_DIR / f"{year}_explanations_cascade.json"
    if not q_path.exists():
        print(f"[skip] {year}: 题目文件不存在 {q_path.name}")
        return []

    q_data = json.loads(q_path.read_text(encoding="utf-8"))
    questions = q_data.get("questions", [])

    # 解析表：以 (year, number) 作 key
    explanations = {}
    if e_path.exists():
        e_data = json.loads(e_path.read_text(encoding="utf-8"))
        for exp in e_data.get("explanations", []):
            explanations[exp["number"]] = exp
    else:
        print(f"[warn] {year}: 解析文件缺失，题目只有答案为空")

    merged = []
    for q in questions:
        exp = explanations.get(q["number"], {})
        merged.append({
            "year": q["year"],
            "number": q["number"],
            "subject": q["subject"],
            "type": q.get("type", "single_choice"),
            "stem": q.get("stem", ""),
            "options": q.get("options") or None,
            "has_image": q.get("has_image", False),
            "image_desc": q.get("image_desc"),
            # 大题在 explanations.json 里 answer 字段为 null，必须用 `or ""` 防 NotNull 违反
            "answer": exp.get("answer") or "",
            "explanation": exp.get("explanation") or "",
        })
    return merged


def build_rag_text(q: dict) -> str:
    """把一道题拼成 RAG 要入库的自然段文本（题干 + 选项 + 官方答案 + 解析）。"""
    parts = [f"【{q['year']}年 第{q['number']}题 · {q['subject'].upper()}】"]
    parts.append(f"题干：{q['stem']}")
    if q.get("options"):
        opt_lines = [f"  {k}. {v}" for k, v in q["options"].items()]
        parts.append("选项：\n" + "\n".join(opt_lines))
    if q.get("has_image") and q.get("image_desc"):
        parts.append(f"（题目含图：{q['image_desc']}）")
    if q.get("answer"):
        parts.append(f"官方答案：{q['answer']}")
    if q.get("explanation"):
        parts.append(f"官方解析：{q['explanation']}")
    return "\n".join(parts)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=None,
                        help="指定年份，默认 2009-2025 全部")
    parser.add_argument("--no-embedding", action="store_true",
                        help="跳过向量化（只写 Question 表）")
    parser.add_argument("--reset", action="store_true",
                        help="重置所有 real_exam 数据（删除 questions + 真题 RAG docs）")
    parser.add_argument("--concurrency", type=int, default=8,
                        help="embedding 并发数")
    args = parser.parse_args()

    # 延迟 import，避免脚本初始化期触碰 DB
    from sqlalchemy import select, func, text
    from app.core.database import async_session, engine, Base
    # 必须先 import 所有 model，Base.metadata 才能解析 FK
    import app.modules.auth.models  # noqa: F401
    import app.modules.quiz.models  # noqa: F401
    import app.modules.rag.models   # noqa: F401
    import app.modules.track.models  # noqa: F401
    import app.modules.notebook.models  # noqa: F401
    import app.modules.exam.models  # noqa: F401
    from app.modules.quiz.models import Question
    from app.modules.quiz.models import Subject as SubjectEnum, QuestionType, QuestionSource
    from app.modules.rag.models import (
        KnowledgeDocument,
        KnowledgeChunk,
        DOC_TYPE_REAL_EXAM,
    )
    from app.modules.rag.service import RAGService

    # 确保扩展 + 表存在
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    years = args.years or list(range(2009, 2026))

    async with async_session() as db:
        # --- reset 模式 ---
        if args.reset:
            print("[reset] 删除 real_exam 题目 + 对应 RAG 文档...")
            await db.execute(text(
                "DELETE FROM knowledge_chunks WHERE document_id IN "
                "(SELECT id FROM knowledge_documents WHERE doc_type = :dt)"
            ), {"dt": DOC_TYPE_REAL_EXAM})
            await db.execute(text(
                "DELETE FROM knowledge_documents WHERE doc_type = :dt"
            ), {"dt": DOC_TYPE_REAL_EXAM})
            await db.execute(text(
                "DELETE FROM questions WHERE source = :s"
            ), {"s": "REAL_EXAM"})  # SQLAlchemy Enum 以名字存 DB，不是 value
            await db.commit()
            print("[reset] done")

        rag_service = RAGService(db)

        # --- 检查已存在的 (year, number) 防重复 ---
        stmt = select(Question.year, Question.content).where(
            Question.source == QuestionSource.REAL_EXAM
        )
        existing_rows = (await db.execute(stmt)).all()
        # 用 (year, content[:30]) 做去重键（JSON 里 number 不直接存在 questions 表）
        existing_keys: set[tuple[int, str]] = {
            (r.year, (r.content or "")[:40]) for r in existing_rows
        }
        if existing_keys:
            print(f"[info] DB 已有 {len(existing_keys)} 道真题，将按 (year, stem前缀) 去重")

        total_new_questions = 0
        total_new_chunks = 0

        for year in years:
            merged = load_year(year)
            if not merged:
                continue

            # 过滤掉已存在的
            to_create = [
                q for q in merged
                if (q["year"], q["stem"][:40]) not in existing_keys
            ]
            if not to_create:
                print(f"[{year}] 全部已入库，跳过")
                continue

            print(f"[{year}] 新增 {len(to_create)} / {len(merged)} 题")

            # 1) 写 questions 表
            question_objs = []
            for q in to_create:
                try:
                    q_obj = Question(
                        subject=SubjectEnum(q["subject"]),
                        question_type=QuestionType(q["type"]),
                        source=QuestionSource.REAL_EXAM,
                        year=q["year"],
                        number=q["number"],  # 直接写入题号，免后续 backfill
                        content=q["stem"],
                        options=q["options"],
                        answer=q["answer"],
                        explanation=q["explanation"],
                        difficulty=0.5,
                        score=2,
                    )
                    question_objs.append(q_obj)
                except Exception as e:
                    print(f"  [skip] {q['year']}-{q['number']}: {e}")

            db.add_all(question_objs)
            await db.flush()  # 拿到 id，不提交
            total_new_questions += len(question_objs)

            # 2) 构建 RAG 文本（不管是否 embedding，文档行都写）
            rag_texts: list[str] = []
            doc_objs: list[KnowledgeDocument] = []
            for q_src, q_obj in zip(to_create, question_objs):
                rag_text = build_rag_text(q_src)
                rag_texts.append(rag_text)
                doc = KnowledgeDocument(
                    title=f"{q_src['year']}年第{q_src['number']}题（{q_src['subject'].upper()}）",
                    subject=q_src["subject"],
                    doc_type=DOC_TYPE_REAL_EXAM,
                    source_type="pdf",
                    source_url=f"data/2009-2025计算机408统考真题/{q_src['year']}年计算机408统考真题.pdf",
                    owner_user_id=None,
                    doc_metadata={
                        "year": q_src["year"],
                        "number": q_src["number"],
                        "question_id": q_obj.id,
                        "subject": q_src["subject"],
                        "answer": q_src["answer"],
                        "has_image": q_src["has_image"],
                    },
                )
                doc_objs.append(doc)
            db.add_all(doc_objs)
            await db.flush()

            # 3) 向量化
            embeddings: list[list[float] | None]
            if args.no_embedding:
                embeddings = [None] * len(rag_texts)
                print(f"  [no-embedding] 跳过向量化")
            else:
                print(f"  正在向量化 {len(rag_texts)} 条（并发 {args.concurrency}）...")
                embeddings = await rag_service._batch_embed(
                    rag_texts, concurrency=args.concurrency
                )

            # 4) 写 chunks
            from app.core.config import get_settings as _gs
            _model_name = _gs().DASHSCOPE_EMBEDDING_MODEL if not args.no_embedding else None
            chunk_objs = []
            for doc, q_src, q_obj, rag_text, emb in zip(
                doc_objs, to_create, question_objs, rag_texts, embeddings
            ):
                chunk = KnowledgeChunk(
                    document_id=doc.id,
                    content=rag_text,
                    embedding=emb,
                    embedding_model=_model_name,
                    chunk_index=0,
                    chunk_metadata={
                        "year": q_src["year"],
                        "number": q_src["number"],
                        "question_id": q_obj.id,
                        "subject": q_src["subject"],
                        "answer": q_src["answer"],
                    },
                )
                chunk_objs.append(chunk)
            db.add_all(chunk_objs)
            total_new_chunks += len(chunk_objs)

            await db.commit()
            print(f"[{year}] 已提交：{len(question_objs)} 题 + {len(chunk_objs)} chunk")

            # 刷新去重集
            for q in to_create:
                existing_keys.add((q["year"], q["stem"][:40]))

        print(f"\n=== 导入完成 ===")
        print(f"新增题目：{total_new_questions}")
        print(f"新增 RAG chunks：{total_new_chunks}")


if __name__ == "__main__":
    asyncio.run(main())
