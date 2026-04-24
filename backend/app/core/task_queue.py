"""Per-user 串行异步任务队列。

用途：把「后台记忆更新」这类慢活丢到后台跑，串行化同一用户的多任务，
避免并发写 profile 导致覆盖冲突。

MVP 只在单进程内可用；重启会丢未完成任务，这对「记忆更新」来说可接受
（下次会话用户再暴露同样信息时，AI 会再次派发）。
"""
from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable

logger = logging.getLogger(__name__)


# user_id -> Queue
_queues: dict[int, asyncio.Queue] = {}
_workers: dict[int, asyncio.Task] = {}
_lock = asyncio.Lock()


async def _worker_loop(user_id: int, queue: asyncio.Queue) -> None:
    while True:
        job = await queue.get()
        try:
            await job()
        except Exception:  # noqa: BLE001
            logger.exception("后台任务失败 user_id=%s", user_id)
        finally:
            queue.task_done()


async def enqueue(user_id: int, job: Callable[[], Awaitable[None]]) -> None:
    """把一个 async 零参函数放入该 user 的队列。首次入队会懒起 worker。"""
    async with _lock:
        q = _queues.get(user_id)
        if q is None:
            q = asyncio.Queue()
            _queues[user_id] = q
            _workers[user_id] = asyncio.create_task(
                _worker_loop(user_id, q), name=f"task_queue_worker_u{user_id}"
            )
    await q.put(job)


def fire_and_forget(user_id: int, job: Callable[[], Awaitable[None]]) -> None:
    """同步上下文的便捷入口；不等待入队完成。"""
    asyncio.create_task(enqueue(user_id, job))
