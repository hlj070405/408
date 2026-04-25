"""DashScope Chat API 串行/并行延迟压测.

直接打 OpenAI 兼容的 chat.completions(stream=True), 测 TTFT + 总耗时 + 输出速率,
帮助判断对话慢是否是上游 API 抖动.

用法:
    python -m scripts.bench_chat_api
    python -m scripts.bench_chat_api --model deepseek-v4-flash --n 10 --concurrency 10

读取 backend/.env 里的 DASHSCOPE_API_KEY / DASHSCOPE_BASE_URL.
"""
from __future__ import annotations

import argparse
import asyncio
import statistics
import time
from dataclasses import dataclass
from typing import Optional

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


PROMPTS = [
    "用一句话解释操作系统中的进程与线程的区别。",
    "用一句话说明 TCP 三次握手的目的。",
    "用一句话解释 cache 与 buffer 的本质区别。",
    "用一句话说明虚拟内存的核心思想。",
    "用一句话解释栈与堆的区别。",
    "用一句话说明流水线冒险的种类。",
    "用一句话解释 B+ 树为何适合磁盘索引。",
    "用一句话说明 RAID 0 与 RAID 1 的区别。",
    "用一句话解释中断与异常的区别。",
    "用一句话说明子网掩码的作用。",
]


@dataclass
class Result:
    idx: int
    ttft_ms: Optional[float]
    total_ms: float
    chars: int
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None


async def one_call(client: AsyncOpenAI, model: str, idx: int, prompt: str, max_tokens: int, debug: bool = False) -> Result:
    t0 = time.perf_counter()
    first_t: Optional[float] = None
    chars = 0
    try:
        if debug:
            print(f"    [#{idx}] requesting...", flush=True)
        stream = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
            max_tokens=max_tokens,
            temperature=0.5,
            extra_body={"enable_thinking": True},
        )
        if debug:
            print(f"    [#{idx}] connected at {(time.perf_counter()-t0)*1000:.0f}ms, awaiting tokens...", flush=True)
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content or ""
            if delta:
                if first_t is None:
                    first_t = time.perf_counter()
                chars += len(delta)
        t1 = time.perf_counter()
        return Result(
            idx=idx,
            ttft_ms=(first_t - t0) * 1000 if first_t else None,
            total_ms=(t1 - t0) * 1000,
            chars=chars,
        )
    except Exception as e:  # noqa: BLE001
        return Result(idx=idx, ttft_ms=None, total_ms=(time.perf_counter() - t0) * 1000, chars=0, error=f"{type(e).__name__}: {e}")


def _summary(label: str, results: list[Result]) -> None:
    ok = [r for r in results if r.ok]
    fail = [r for r in results if not r.ok]
    print(f"\n--- {label} ---")
    print(f"成功 {len(ok)}/{len(results)}")
    if ok:
        ttfts = [r.ttft_ms for r in ok if r.ttft_ms is not None]
        totals = [r.total_ms for r in ok]
        rates = [r.chars / (r.total_ms / 1000) for r in ok if r.total_ms > 0]
        if ttfts:
            print(
                f"TTFT  ms: mean={statistics.mean(ttfts):.0f}  p50={statistics.median(ttfts):.0f}"
                f"  p95={_pct(ttfts, 95):.0f}  min={min(ttfts):.0f}  max={max(ttfts):.0f}"
            )
        print(
            f"Total ms: mean={statistics.mean(totals):.0f}  p50={statistics.median(totals):.0f}"
            f"  p95={_pct(totals, 95):.0f}  min={min(totals):.0f}  max={max(totals):.0f}"
        )
        if rates:
            print(f"输出速率 chars/s: mean={statistics.mean(rates):.1f}  min={min(rates):.1f}  max={max(rates):.1f}")
    for r in fail:
        print(f"  ✗ #{r.idx} {r.error}")


def _pct(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    k = (len(s) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


async def run_serial(client: AsyncOpenAI, model: str, n: int, max_tokens: int) -> list[Result]:
    out: list[Result] = []
    for i in range(n):
        prompt = PROMPTS[i % len(PROMPTS)]
        r = await one_call(client, model, i, prompt, max_tokens)
        flag = "OK" if r.ok else "ERR"
        ttft = f"{r.ttft_ms:.0f}" if r.ttft_ms else "-"
        print(f"  [serial #{i:02d}] {flag} ttft={ttft}ms total={r.total_ms:.0f}ms chars={r.chars}")
        out.append(r)
    return out


async def run_parallel(client: AsyncOpenAI, model: str, n: int, max_tokens: int) -> list[Result]:
    tasks = [
        one_call(client, model, i, PROMPTS[i % len(PROMPTS)], max_tokens) for i in range(n)
    ]
    out = await asyncio.gather(*tasks)
    for r in sorted(out, key=lambda x: x.idx):
        flag = "OK" if r.ok else "ERR"
        ttft = f"{r.ttft_ms:.0f}" if r.ttft_ms else "-"
        print(f"  [parallel #{r.idx:02d}] {flag} ttft={ttft}ms total={r.total_ms:.0f}ms chars={r.chars}")
    return list(out)


async def main() -> None:
    parser = argparse.ArgumentParser()
    settings = get_settings()
    parser.add_argument("--model", default=settings.DASHSCOPE_CHAT_MODEL)
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--max-tokens", type=int, default=200)
    args = parser.parse_args()

    if not settings.DASHSCOPE_API_KEY:
        print("缺少 DASHSCOPE_API_KEY"); return

    print(f"模型: {args.model}")
    print(f"Base: {settings.DASHSCOPE_BASE_URL}")
    print(f"max_tokens={args.max_tokens}  serial_n={args.n}  parallel={args.concurrency}")

    # 不走系统代理（梯子），直连 DashScope
    http_async = httpx.AsyncClient(timeout=httpx.Timeout(120.0), trust_env=False)
    client = AsyncOpenAI(
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        timeout=120,
        http_client=http_async,
    )

    # 1 次预热（建 TLS / 路由），结果不计入
    print("\n[warmup]", flush=True)
    w = await one_call(client, args.model, -1, PROMPTS[0], 50, debug=True)
    flag = "OK" if w.ok else "ERR"
    ttft = f"{w.ttft_ms:.0f}" if w.ttft_ms else "-"
    print(f"  warmup {flag} ttft={ttft}ms total={w.total_ms:.0f}ms")

    print("\n[serial]")
    serial = await run_serial(client, args.model, args.n, args.max_tokens)

    print("\n[parallel]")
    t0 = time.perf_counter()
    parallel = await run_parallel(client, args.model, args.concurrency, args.max_tokens)
    wall = (time.perf_counter() - t0) * 1000
    print(f"  并行总墙钟: {wall:.0f}ms")

    _summary("串行", serial)
    _summary("并行", parallel)


if __name__ == "__main__":
    asyncio.run(main())
