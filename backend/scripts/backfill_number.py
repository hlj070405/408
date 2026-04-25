"""一次性脚本：从 questions_raw JSON 回填 questions.number 字段。

用法: cd backend && python -m scripts.backfill_number
"""
import asyncio
import sys
import json
from pathlib import Path

try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "questions_raw"


async def backfill():
    from sqlalchemy import select, update
    from app.core.database import async_session
    from app.modules.quiz.models import Question

    # 1. 收集所有 JSON 中的 (year, number, stem) 映射
    mapping: dict[tuple[int, str], str] = {}  # (year, stem[:80]) -> number
    for fp in sorted(DATA_DIR.glob("*_questions_*.json")):
        with open(fp, encoding="utf-8") as f:
            data = json.load(f)
        year = data.get("year")
        if not year:
            continue
        for q in data.get("questions", []):
            stem = q.get("stem", "")[:80]
            number = q.get("number")
            if number:
                mapping[(year, stem)] = number

    print(f"从 JSON 加载了 {len(mapping)} 条 (year, stem) -> number 映射")

    # 2. 遍历 DB 中 source=real_exam 且 number 为空的题目
    async with async_session() as db:
        result = await db.execute(
            select(Question).where(
                Question.source == "real_exam",
                Question.year.isnot(None),
                Question.number.is_(None),
            )
        )
        questions = result.scalars().all()
        print(f"DB 中待回填的真题: {len(questions)} 条")

        updated = 0
        for q in questions:
            stem_key = q.content[:80]
            number = mapping.get((q.year, stem_key))
            if number:
                q.number = number
                updated += 1
            else:
                # 尝试模糊匹配：去掉 LaTeX 空白差异
                for (y, s), n in mapping.items():
                    if y == q.year and s.replace(" ", "").replace("$", "") == stem_key.replace(" ", "").replace("$", ""):
                        q.number = n
                        updated += 1
                        break

        await db.commit()
        print(f"成功回填 {updated} 条题目的 number 字段")


if __name__ == "__main__":
    asyncio.run(backfill())
