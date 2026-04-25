"""测 memory worker 全路耗时。

新版 worker 是单次 LLM 调用,直接计时 run_memory_mode 即可。

用法:
    python scripts/bench_memory_worker.py [user_id]
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

# Windows 上 asyncio 默认 Proactor,psycopg 不支持。生产用 uvicorn 自带 selector loop,无此问题。
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

# 让 SQLAlchemy metadata 完整,避免外键引用表找不到
import app.modules.auth.models  # noqa: F401
import app.modules.quiz.models  # noqa: F401
import app.modules.memory.models  # noqa: F401

from app.core.database import async_session
from app.modules.memory.service import MemoryService
from app.modules.memory.worker import run_memory_mode


# ---------- 合成对话 ----------

SYNTHETIC_SNAPSHOT = [
    SystemMessage(content="你是 408 助教..."),  # 会被 _render_transcript 丢弃
    HumanMessage(content="老师我做 2023 年 408 真题第 25 题,关于 B+ 树插入的,卡住了。"),
    AIMessage(content="好的我们一起看。先复习下 B+ 树的关键性质:每个非根节点至少 ⌈m/2⌉ 个孩子...你能描述下当前节点状态吗?"),
    HumanMessage(content="嗯…我老是分不清 B 树和 B+ 树的区别。B+ 树叶子节点是不是有指针互连?"),
    AIMessage(content="对!这是 B+ 树的核心特征,叶子串成有序链表,支持范围查询。B 树没有这个。给你 5 积分~"),
    HumanMessage(content="谢谢!那我还想问下今晚要不要刷计组,我感觉自己计组好弱,流水线那块完全没思路。"),
    AIMessage(content="听起来计组是当前的薄弱点。我建议今晚先用 1 小时把流水线冒险(数据/控制/结构)梳理一遍,我可以推一道 2022 年真题给你练手。"),
    HumanMessage(content="好,你就给我推那道题吧。我目标是 12 月考研,计组想冲 30 分。"),
    AIMessage(content="收到目标。这是 2022 年第 13 题(question:13),先自己做 5 分钟再来对答案。"),
]


async def run_once(user_id: int) -> None:
    print("=" * 60)
    print(f">>> 启动 memory worker (user_id={user_id})")

    # before
    try:
        async with async_session() as db:
            profile_before = await MemoryService(db).get_profile(user_id)
    except Exception as e:
        print(f"读 before profile 异常: {type(e).__name__}: {e}")
        profile_before = "(读取失败)"

    t0 = time.perf_counter()
    await run_memory_mode(user_id, SYNTHETIC_SNAPSHOT)
    total = time.perf_counter() - t0

    # after
    try:
        async with async_session() as db:
            profile_after = await MemoryService(db).get_profile(user_id)
    except Exception as e:
        print(f"读 after profile 异常: {type(e).__name__}: {e}")
        profile_after = "(读取失败)"

    print("=" * 60)
    print(f"总耗时: {total*1000:.0f}ms ({total:.2f}s)")
    print()
    print(f"--- profile before ({len(profile_before)} 字) ---")
    print(profile_before[:600] + ("..." if len(profile_before) > 600 else ""))
    print()
    print(f"--- profile after ({len(profile_after)} 字) ---")
    print(profile_after[:600] + ("..." if len(profile_after) > 600 else ""))
    print()
    print(f"是否更新: {'是' if profile_before != profile_after else '否 (worker 决定不更新)'}")


async def main():
    user_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    await run_once(user_id)


if __name__ == "__main__":
    asyncio.run(main())
