"""排查：langchain ChatOpenAI 流式时 chunk 实际数据形态。"""
import asyncio
import json
from langchain_openai import ChatOpenAI
from langchain_openai.chat_models.base import _convert_delta_to_message_chunk

from app.core.config import get_settings


async def main():
    s = get_settings()
    # 直接打 openai SDK 看 chunk dict
    from openai import AsyncOpenAI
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
        d = chunk.model_dump()
        delta = d.get("choices", [{}])[0].get("delta", {}) if d.get("choices") else {}
        if n < 4:
            print(f"--- chunk {n} ---")
            print(json.dumps(delta, ensure_ascii=False)[:200])
            # 用 langchain 的转换函数试一下
            from langchain_core.messages import AIMessageChunk
            mc = _convert_delta_to_message_chunk(delta, AIMessageChunk)
            print(f"langchain: content={mc.content!r}  add_kwargs={mc.additional_kwargs}")
        n += 1
        if n > 5:
            break
    print(f"\ntotal chunks (truncated)={n}")


if __name__ == "__main__":
    asyncio.run(main())
