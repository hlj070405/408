"""
阿里云百炼 Qwen API 速度测试
用法: python scripts/test_qwen_speed.py
"""
import time
import os

try:
    from openai import OpenAI
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "openai"])
    from openai import OpenAI

API_KEY = os.environ.get("DASHSCOPE_API_KEY", "your_api_key_here")
BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

MODELS = [
    "qwen-turbo",
    "qwen-plus",
    "qwen-max",
]

TEST_PROMPT = "请用一句话解释什么是操作系统的进程调度。"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def test_model(model: str):
    print(f"\n{'='*50}")
    print(f"模型: {model}")
    print(f"Prompt: {TEST_PROMPT}")

    # 测 TTFT (Time To First Token)
    start = time.perf_counter()
    first_token_time = None
    full_response = ""

    try:
        stream = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": TEST_PROMPT}],
            stream=True,
            max_tokens=200,
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                if first_token_time is None:
                    first_token_time = time.perf_counter()
                full_response += chunk.choices[0].delta.content

        end = time.perf_counter()
        ttft = (first_token_time - start) * 1000 if first_token_time else None
        total = (end - start) * 1000
        tokens = len(full_response)

        print(f"TTFT (首Token延迟): {ttft:.0f} ms" if ttft else "TTFT: N/A")
        print(f"总耗时: {total:.0f} ms")
        print(f"输出字符数: {tokens}")
        print(f"生成速度: {tokens / (total/1000):.1f} chars/s")
        print(f"回复: {full_response[:100]}...")

    except Exception as e:
        print(f"错误: {e}")


if __name__ == "__main__":
    if API_KEY == "your_api_key_here":
        print("请设置环境变量 DASHSCOPE_API_KEY 或直接修改脚本中的 API_KEY")
    else:
        for model in MODELS:
            test_model(model)
        print("\n测试完成！")
