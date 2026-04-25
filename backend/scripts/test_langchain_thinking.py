"""验证 langchain_openai ChatOpenAI + enable_thinking 流式下 reasoning 走哪个字段。"""
import asyncio
from langchain_openai import ChatOpenAI

from app.core.config import get_settings


async def main():
    s = get_settings()
    llm = ChatOpenAI(
        model=s.DASHSCOPE_CHAT_MODEL,
        api_key=s.DASHSCOPE_API_KEY,
        base_url=s.DASHSCOPE_BASE_URL,
        max_tokens=80,
        extra_body={"enable_thinking": True},
    )
    saw_rc_in_kwargs = False
    saw_content = 0
    saw_rc_chars = 0
    async for chunk in llm.astream("你是谁"):
        ak = getattr(chunk, "additional_kwargs", None) or {}
        rc = ak.get("reasoning_content")
        if rc:
            saw_rc_in_kwargs = True
            saw_rc_chars += len(rc)
        if chunk.content:
            saw_content += len(chunk.content)
        # 第一次收到 chunk 时打一行供观察
        if (saw_content + saw_rc_chars) < 30:
            print(f"chunk: content={chunk.content!r}  add_kwargs_keys={list(ak.keys())}")
    print(f"\nsaw_rc_in_kwargs={saw_rc_in_kwargs}  rc_chars={saw_rc_chars}  content_chars={saw_content}")


if __name__ == "__main__":
    asyncio.run(main())
