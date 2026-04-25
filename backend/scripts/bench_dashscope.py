"""测试阿里云 DashScope (OpenAI 兼容模式) 响应速度。
- TTFB (首字节)
- 总耗时
- 输出 token 数
- tokens/sec
对 chat / memory / embedding 三个模型分别测试。
"""
import asyncio
import os
import sys
import time
from pathlib import Path

# 加载 .env
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

import httpx

API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
CHAT_MODEL = os.getenv("DASHSCOPE_CHAT_MODEL", "deepseek-v4-pro")
MEMORY_MODEL = os.getenv("DASHSCOPE_MEMORY_MODEL", "deepseek-v4-flash")
EMB_MODEL = os.getenv("DASHSCOPE_EMBEDDING_MODEL", "text-embedding-v4")

PROMPT = "用一句话解释 TCP 三次握手。"


async def bench_chat_stream(model: str, rounds: int = 3):
    print(f"\n=== [STREAM] {model} ===")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": True,
        "max_tokens": 256,
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        for i in range(rounds):
            t0 = time.perf_counter()
            ttfb = None
            chars = 0
            chunks = 0
            try:
                async with client.stream(
                    "POST", f"{BASE_URL}/chat/completions",
                    headers=headers, json=payload,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        print(f"  round {i+1}: HTTP {resp.status_code} {body[:200]!r}")
                        continue
                    async for line in resp.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        if ttfb is None:
                            ttfb = time.perf_counter() - t0
                        chunks += 1
                        chars += len(data)
                total = time.perf_counter() - t0
                print(f"  round {i+1}: TTFB={ttfb:.2f}s total={total:.2f}s chunks={chunks} chars={chars} speed={chars/max(total,0.01):.0f} char/s")
            except Exception as e:
                print(f"  round {i+1}: ERROR {type(e).__name__}: {e}")


async def bench_chat_nonstream(model: str, rounds: int = 2):
    print(f"\n=== [NON-STREAM] {model} ===")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": 256,
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        for i in range(rounds):
            t0 = time.perf_counter()
            try:
                resp = await client.post(
                    f"{BASE_URL}/chat/completions",
                    headers=headers, json=payload,
                )
                total = time.perf_counter() - t0
                if resp.status_code != 200:
                    print(f"  round {i+1}: HTTP {resp.status_code} {resp.text[:200]}")
                    continue
                j = resp.json()
                usage = j.get("usage", {})
                out = usage.get("completion_tokens", 0)
                print(f"  round {i+1}: total={total:.2f}s out_tokens={out} speed={out/max(total,0.01):.1f} tok/s")
            except Exception as e:
                print(f"  round {i+1}: ERROR {type(e).__name__}: {e}")


async def bench_embedding(model: str, rounds: int = 3):
    print(f"\n=== [EMBED] {model} ===")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": model, "input": "TCP 三次握手", "dimensions": 1024}
    async with httpx.AsyncClient(timeout=30.0) as client:
        for i in range(rounds):
            t0 = time.perf_counter()
            try:
                resp = await client.post(
                    f"{BASE_URL}/embeddings", headers=headers, json=payload,
                )
                total = time.perf_counter() - t0
                if resp.status_code != 200:
                    print(f"  round {i+1}: HTTP {resp.status_code} {resp.text[:200]}")
                    continue
                print(f"  round {i+1}: total={total:.2f}s")
            except Exception as e:
                print(f"  round {i+1}: ERROR {type(e).__name__}: {e}")


async def main():
    if not API_KEY:
        print("ERROR: DASHSCOPE_API_KEY 未配置")
        sys.exit(1)
    print(f"BASE_URL = {BASE_URL}")
    print(f"CHAT     = {CHAT_MODEL}")
    print(f"MEMORY   = {MEMORY_MODEL}")
    print(f"EMBED    = {EMB_MODEL}")

    await bench_embedding(EMB_MODEL)
    await bench_chat_stream(MEMORY_MODEL)
    await bench_chat_stream(CHAT_MODEL)
    await bench_chat_nonstream(MEMORY_MODEL)
    await bench_chat_nonstream(CHAT_MODEL)


if __name__ == "__main__":
    asyncio.run(main())
