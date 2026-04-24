"""快速验证 DashScope API 切换后 embedding + chat 都能正常工作。"""
import asyncio
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import get_settings
from app.core.http import get_http_client, close_http_client

settings = get_settings()


async def test_embedding():
    print("=" * 50)
    print("测试 Embedding API")
    print(f"  模型: {settings.DASHSCOPE_EMBEDDING_MODEL}")
    print(f"  维度: {settings.DASHSCOPE_EMBEDDING_DIM}")

    client = get_http_client()
    payload = {
        "model": settings.DASHSCOPE_EMBEDDING_MODEL,
        "input": "什么是操作系统的进程调度？",
        "dimensions": settings.DASHSCOPE_EMBEDDING_DIM,
    }
    t0 = time.perf_counter()
    resp = await client.post(
        f"{settings.DASHSCOPE_BASE_URL}/embeddings",
        headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
        json=payload,
    )
    elapsed = (time.perf_counter() - t0) * 1000
    resp.raise_for_status()
    data = resp.json()
    vec = data["data"][0]["embedding"]
    print(f"  ✓ 返回维度: {len(vec)}")
    print(f"  ✓ 耗时: {elapsed:.0f} ms")
    assert len(vec) == settings.DASHSCOPE_EMBEDDING_DIM, f"维度不匹配: {len(vec)} != {settings.DASHSCOPE_EMBEDDING_DIM}"
    print("  ✓ Embedding 测试通过!")


async def test_chat():
    print("\n" + "=" * 50)
    print("测试 Chat API")
    print(f"  模型: {settings.DASHSCOPE_CHAT_MODEL}")

    client = get_http_client()
    payload = {
        "model": settings.DASHSCOPE_CHAT_MODEL,
        "messages": [{"role": "user", "content": "用一句话解释TCP三次握手。"}],
        "max_tokens": 200,
        "stream": False,
    }
    t0 = time.perf_counter()
    resp = await client.post(
        f"{settings.DASHSCOPE_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
        json=payload,
    )
    elapsed = (time.perf_counter() - t0) * 1000
    resp.raise_for_status()
    data = resp.json()
    reply = data["choices"][0]["message"]["content"]
    print(f"  ✓ 耗时: {elapsed:.0f} ms")
    print(f"  ✓ 回复: {reply[:120]}...")
    print("  ✓ Chat 测试通过!")


async def test_chat_stream():
    print("\n" + "=" * 50)
    print("测试 Chat Streaming (模拟 Agent 场景)")
    print(f"  模型: {settings.DASHSCOPE_CHAT_MODEL}")

    from openai import AsyncOpenAI  # noqa: E402
    client = AsyncOpenAI(
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
    )

    t0 = time.perf_counter()
    first_token = None
    full = ""
    stream = await client.chat.completions.create(
        model=settings.DASHSCOPE_CHAT_MODEL,
        messages=[{"role": "user", "content": "B+树和B树的区别是什么？简要说明。"}],
        max_tokens=300,
        stream=True,
    )
    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            if first_token is None:
                first_token = (time.perf_counter() - t0) * 1000
            full += chunk.choices[0].delta.content

    total = (time.perf_counter() - t0) * 1000
    print(f"  ✓ TTFT: {first_token:.0f} ms")
    print(f"  ✓ 总耗时: {total:.0f} ms")
    print(f"  ✓ 输出: {full[:120]}...")
    print("  ✓ Streaming 测试通过!")


async def main():
    print(f"DashScope BASE_URL: {settings.DASHSCOPE_BASE_URL}")
    print(f"DashScope API_KEY: {settings.DASHSCOPE_API_KEY[:8]}...{settings.DASHSCOPE_API_KEY[-4:]}\n")

    try:
        await test_embedding()
        await test_chat()
        await test_chat_stream()
        print("\n" + "=" * 50)
        print("🎉 全部测试通过！DashScope API 切换成功！")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await close_http_client()


if __name__ == "__main__":
    asyncio.run(main())
