"""并行速度筛选: 让每个候选 chat 模型完整输出"你好"×50, 15s 硬上限。

思路:
- 全部模型同时 asyncio.gather 发起
- asyncio.wait_for 包裹每个任务, 15s 超时
- 只看能不能在 15s 内完整响应, 以及首字延迟
- 输出是极短文本 (约 100 字节), 能过筛的就代表全链路 p50 延迟 OK

不判分对错, 纯测速度与可用性。
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

API_KEY = os.getenv("DASHSCOPE_API_KEY")
BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
HARD_LIMIT_SEC = 15.0

# 覆盖硅基上能跑 chat/completions 的主要模型家族
CANDIDATES = [
    # DeepSeek
    "deepseek-ai/DeepSeek-V3",
    "deepseek-ai/DeepSeek-V3.1-Terminus",
    "deepseek-ai/DeepSeek-V3.2",
    "deepseek-ai/DeepSeek-R1",
    # Qwen 非推理
    "Qwen/Qwen3-235B-A22B-Instruct-2507",
    "Qwen/Qwen3.5-397B-A17B",
    "Qwen/Qwen3.5-122B-A10B",
    "Qwen/Qwen3.5-35B-A3B",
    "Qwen/Qwen3.5-27B",
    "Qwen/Qwen3.5-9B",
    "Qwen/Qwen3.6-27B",
    "Qwen/Qwen3.6-35B-A3B",
    "Qwen/Qwen3-30B-A3B-Instruct-2507",
    "Qwen/Qwen3-32B",
    # Kimi
    "moonshotai/Kimi-K2-Instruct-0905",
    "moonshotai/Kimi-K2-Thinking",
    "Pro/moonshotai/Kimi-K2.6",
    "Pro/moonshotai/Kimi-K2.5",
    # GLM
    "zai-org/GLM-4.6",
    "zai-org/GLM-4.5-Air",
    "Pro/zai-org/GLM-5",
    "Pro/zai-org/GLM-5.1",
    "Pro/zai-org/GLM-4.7",
    # MiniMax
    "MiniMaxAI/MiniMax-M2.5",
    "Pro/MiniMaxAI/MiniMax-M2.5",
    # Step / Hunyuan
    "stepfun-ai/Step-3.5-Flash",
    "tencent/Hunyuan-A13B-Instruct",
    # QwQ 推理
    "Qwen/QwQ-32B",
]

PROMPT = (
    "请只输出一行内容: 50个连续的'好'字, 不要任何其他文字、标点或解释。"
    "也就是 '好好好好好...' 共 50 个字。"
)


async def measure(client: httpx.AsyncClient, model: str) -> dict:
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": True,
        "max_tokens": 128,
        "temperature": 0,
    }
    t0 = time.time()
    first_sec: Optional[float] = None
    chars = 0
    status = 0
    err: Optional[str] = None
    try:
        async with client.stream(
            "POST", f"{BASE_URL}/chat/completions",
            json=payload, headers=headers, timeout=HARD_LIMIT_SEC + 5,
        ) as resp:
            status = resp.status_code
            if status != 200:
                body = (await resp.aread()).decode("utf-8", errors="replace")[:200]
                err = body
            else:
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    data = line[6:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    delta = (obj.get("choices") or [{}])[0].get("delta") or {}
                    piece = delta.get("content") or ""
                    if piece:
                        if first_sec is None:
                            first_sec = time.time() - t0
                        chars += len(piece)
    except asyncio.TimeoutError:
        err = "wall_timeout"
    except Exception as e:
        err = f"{type(e).__name__}: {str(e)[:120]}"
    total = time.time() - t0
    return {
        "model": model,
        "status": status,
        "err": err,
        "first_sec": round(first_sec, 2) if first_sec else None,
        "total_sec": round(total, 2),
        "chars": chars,
    }


async def run_one(client: httpx.AsyncClient, model: str) -> dict:
    try:
        return await asyncio.wait_for(measure(client, model), timeout=HARD_LIMIT_SEC)
    except asyncio.TimeoutError:
        return {
            "model": model, "status": 0, "err": "wall_timeout",
            "first_sec": None, "total_sec": HARD_LIMIT_SEC, "chars": 0,
        }


async def main() -> None:
    print(f"并行筛选 {len(CANDIDATES)} 个模型, 15s 硬上限\n")
    async with httpx.AsyncClient() as client:
        tasks = [run_one(client, m) for m in CANDIDATES]
        results = await asyncio.gather(*tasks)

    # 排序: 先按通过 (total<=15 且 chars>0) 再按 total_sec 升序
    def sort_key(r: dict):
        passed = r["err"] is None and r["chars"] > 0 and r["total_sec"] <= HARD_LIMIT_SEC
        return (0 if passed else 1, r["total_sec"])
    results.sort(key=sort_key)

    out_dir = Path(__file__).parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "speed_filter_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"{'model':<44} {'first':>8} {'total':>8} {'chars':>6}  status")
    print("-" * 90)
    passed_cnt = 0
    for r in results:
        passed = r["err"] is None and r["chars"] > 0 and r["total_sec"] <= HARD_LIMIT_SEC
        tag = "PASS" if passed else (r["err"] or f"http {r['status']}")
        first = f"{r['first_sec']:.2f}s" if r['first_sec'] else "-"
        total = f"{r['total_sec']:.2f}s"
        print(f"{r['model']:<44} {first:>8} {total:>8} {r['chars']:>6}  {tag[:40]}")
        if passed:
            passed_cnt += 1

    print(f"\n15s 内完整响应: {passed_cnt}/{len(results)} 个")


if __name__ == "__main__":
    asyncio.run(main())
