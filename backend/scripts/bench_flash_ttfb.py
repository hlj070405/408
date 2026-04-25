"""测 flash 的 TTFB / 输出速率,用来给 LLMRouter 选阈值。
跑 8 轮(冷+热),分别记录:
- connect: TCP+TLS+HTTP 头返回耗时
- ttfb_data: 第一个 SSE data 行
- ttfb_token: 第一个非空 content token
- 平均 char/s
"""
import asyncio
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import httpx
import json

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
BASE = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
MODEL = os.getenv("DASHSCOPE_MEMORY_MODEL", "deepseek-v4-flash")

PROMPTS = [
    "你是谁",
    "用一句话解释 TCP 三次握手。",
    "讲讲 OS 进程和线程的区别。",
    "什么是 B+ 树?",
]


async def one(client: httpx.AsyncClient, prompt: str, idx: int):
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "max_tokens": 256,
    }
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    t0 = time.perf_counter()
    connect_t = ttfb_data = ttfb_token = None
    chars = 0
    chunks = 0
    try:
        async with client.stream("POST", f"{BASE}/chat/completions", headers=headers, json=payload) as resp:
            connect_t = time.perf_counter() - t0
            if resp.status_code != 200:
                body = await resp.aread()
                print(f"  [{idx}] HTTP {resp.status_code} {body[:120]!r}")
                return
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                if ttfb_data is None:
                    ttfb_data = time.perf_counter() - t0
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    j = json.loads(data)
                    delta = j["choices"][0].get("delta", {})
                    content = delta.get("content") or ""
                    if content and ttfb_token is None:
                        ttfb_token = time.perf_counter() - t0
                    if content:
                        chars += len(content)
                        chunks += 1
                except Exception:
                    pass
        total = time.perf_counter() - t0
        rate = chars / max(total - (ttfb_token or 0), 0.01)
        print(
            f"  [{idx}] connect={connect_t*1000:5.0f}ms  ttfb_data={(ttfb_data or 0)*1000:5.0f}ms  "
            f"ttfb_token={(ttfb_token or 0)*1000:5.0f}ms  total={total:.2f}s  chars={chars}  "
            f"rate≈{rate:.0f} char/s"
        )
    except Exception as e:
        print(f"  [{idx}] ERR {type(e).__name__}: {e}")


async def main():
    if not API_KEY:
        print("ERROR: DASHSCOPE_API_KEY 未配置")
        return
    print(f"MODEL = {MODEL}")
    print(f"BASE  = {BASE}\n")
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 冷启动一次
        print("--- 冷启动 (新连接) ---")
        await one(client, PROMPTS[0], 0)
        # 热路径(连接复用)
        print("\n--- 热路径 (keep-alive 复用) ---")
        for i, p in enumerate(PROMPTS, 1):
            await one(client, p, i)
        # 再开一个 client 模拟新会话
        print("\n--- 新 client 冷启动 ---")
    async with httpx.AsyncClient(timeout=60.0) as client2:
        await one(client2, PROMPTS[1], 99)


if __name__ == "__main__":
    asyncio.run(main())
