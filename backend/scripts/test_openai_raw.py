"""直接 openai SDK 流式，看 delta 上 reasoning_content / content 是否分开。"""
import asyncio
from openai import AsyncOpenAI
from app.core.config import get_settings


async def main():
    s = get_settings()
    client = AsyncOpenAI(api_key=s.DASHSCOPE_API_KEY, base_url=s.DASHSCOPE_BASE_URL)
    stream = await client.chat.completions.create(
        model=s.DASHSCOPE_CHAT_MODEL,
        messages=[{"role": "user", "content": "你是谁"}],
        stream=True,
        max_tokens=80,
        extra_body={"enable_thinking": True},
    )
    n = 0
    async for chunk in stream:
        if not chunk.choices:
            continue
        d = chunk.choices[0].delta
        rc = getattr(d, "reasoning_content", None)
        c = d.content
        if n < 8:
            print(f"delta: content={c!r}  reasoning_content={(rc[:30]+'...') if rc else rc!r}")
        n += 1
    print(f"\ntotal chunks={n}")


if __name__ == "__main__":
    asyncio.run(main())
