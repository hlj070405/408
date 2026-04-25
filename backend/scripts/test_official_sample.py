"""官方示例：流式 + 显式 reasoning_content 字段。
用来排查是否上游慢。
"""
import os
import time

from openai import OpenAI

from app.core.config import get_settings


def main():
    settings = get_settings()
    api_key = os.getenv("DASHSCOPE_API_KEY") or settings.DASHSCOPE_API_KEY
    base_url = settings.DASHSCOPE_BASE_URL

    client = OpenAI(api_key=api_key, base_url=base_url)

    messages = [{"role": "user", "content": "你是谁"}]
    t0 = time.perf_counter()
    print(f"[t={0:.0f}ms] sending request...", flush=True)
    completion = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=messages,
        extra_body={"enable_thinking": True},
        stream=True,
    )
    t_connected = time.perf_counter()
    print(f"[t={(t_connected-t0)*1000:.0f}ms] connected, awaiting tokens...", flush=True)

    is_answering = False
    first_reasoning_t = None
    first_answer_t = None
    print("\n" + "=" * 20 + "思考过程" + "=" * 20)
    for chunk in completion:
        delta = chunk.choices[0].delta
        if hasattr(delta, "reasoning_content") and delta.reasoning_content is not None:
            if first_reasoning_t is None:
                first_reasoning_t = time.perf_counter()
                print(f"\n[ttft_reasoning={(first_reasoning_t-t0)*1000:.0f}ms]", flush=True)
            if not is_answering:
                print(delta.reasoning_content, end="", flush=True)
        if hasattr(delta, "content") and delta.content:
            if first_answer_t is None:
                first_answer_t = time.perf_counter()
                print(f"\n[ttft_answer={(first_answer_t-t0)*1000:.0f}ms]", flush=True)
            if not is_answering:
                print("\n" + "=" * 20 + "完整回复" + "=" * 20)
                is_answering = True
            print(delta.content, end="", flush=True)
    t_end = time.perf_counter()
    print(f"\n\n[total={(t_end-t0)*1000:.0f}ms]")


if __name__ == "__main__":
    main()
