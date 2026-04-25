"""极简测 qwen 旗舰 model 在 DashScope 上的 TTFB 与总耗时。

跑几个候选 id（DashScope 端命名经常变），活的就出数，死的就 404。
"""
import asyncio
import time

from openai import AsyncOpenAI, NotFoundError, BadRequestError
from app.core.config import get_settings


CANDIDATES = [
    "qwen3-max-preview",
    "qwen3.6-max-preview",
    "qwen-max-preview",
    "qwen-max-latest",
    "qwen-max",
]
PROMPT = "你是谁"


async def bench(model: str) -> None:
    s = get_settings()
    client = AsyncOpenAI(api_key=s.DASHSCOPE_API_KEY, base_url=s.DASHSCOPE_BASE_URL)
    t0 = time.perf_counter()
    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": PROMPT}],
            stream=True,
            extra_body={"enable_thinking": True, "max_tokens": 100},
        )
    except (NotFoundError, BadRequestError) as e:
        print(f"[{model}] ❌ {type(e).__name__}: {str(e)[:120]}")
        return

    ttfb = None
    rc_chars = 0
    content_chars = 0
    n = 0
    async for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        rc = getattr(delta, "reasoning_content", None)
        if rc:
            rc_chars += len(rc)
            if ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
        if delta.content:
            content_chars += len(delta.content)
            if ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
        n += 1
    total = (time.perf_counter() - t0) * 1000
    print(
        f"[{model}] ✅ TTFB={ttfb:.0f}ms  total={total:.0f}ms  "
        f"chunks={n}  reasoning={rc_chars}c  content={content_chars}c"
    )


async def main() -> None:
    for m in CANDIDATES:
        await bench(m)


if __name__ == "__main__":
    asyncio.run(main())
