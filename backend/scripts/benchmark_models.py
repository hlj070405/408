"""
SiliconFlow 多模型困难题 benchmark。

目标:
- 对比候选 chat 模型在 408 典型困难题上的首字延迟 + 完整响应延迟 + 准确率
- 找到 "默认档" 和 "深度档" 两个模型

做法:
- 直连 SiliconFlow /v1/chat/completions (绕开 agent stack, 只看模型本身)
- 每题都要求模型以 "最终答案: N" 固定格式结尾, 用正则抽取作客观判分
- 流式 stream=true 以获取首字延迟
- 20s UX 超时上限: 超过标红但仍计算准确率
- 总超时 60s 保底避免卡死

用法: python -m scripts.benchmark_models
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

API_KEY = os.getenv("DASHSCOPE_API_KEY")
BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

UX_BUDGET_SEC = 20.0   # 超过即 "体验不可接受"
HARD_TIMEOUT = 90.0    # 绝对超时


# --------- 候选模型 (从 /v1/models 列表里挑的, 覆盖不同家族和档位) ---------

MODELS: list[dict] = [
    # DeepSeek 家族
    {"id": "deepseek-ai/DeepSeek-V3", "family": "DeepSeek", "tier": "旧基线", "reasoning": False},
    {"id": "deepseek-ai/DeepSeek-V3.1-Terminus", "family": "DeepSeek", "tier": "稳定", "reasoning": False},
    {"id": "deepseek-ai/DeepSeek-V3.2", "family": "DeepSeek", "tier": "最新非推理", "reasoning": False},
    {"id": "deepseek-ai/DeepSeek-R1", "family": "DeepSeek", "tier": "推理", "reasoning": True},
    # Qwen
    {"id": "Qwen/Qwen3-235B-A22B-Instruct-2507", "family": "Qwen", "tier": "大 MoE 非推理", "reasoning": False},
    {"id": "Qwen/Qwen3.5-397B-A17B", "family": "Qwen", "tier": "最大", "reasoning": False},
    # Kimi
    {"id": "moonshotai/Kimi-K2-Thinking", "family": "Moonshot", "tier": "推理", "reasoning": True},
    # GLM
    {"id": "zai-org/GLM-4.6", "family": "ZhipuAI", "tier": "非推理", "reasoning": False},
]


# --------- 困难题集 (都是可客观判分的数值/标量答案) ---------

QUESTIONS: list[dict] = [
    {
        "id": "Q1_LRU",
        "label": "LRU 页面置换 缺页数",
        "prompt": (
            "题目: 页面引用串 [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], 物理页框 3 个, "
            "使用 LRU 算法。请你逐步模拟并计算总的缺页次数 (冷启动的载入也计作缺页)。"
            "请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "10",
    },
    {
        "id": "Q2_OPT",
        "label": "OPT 页面置换 缺页数",
        "prompt": (
            "题目: 页面引用串 [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], 物理页框 3 个, "
            "使用 OPT (最佳页面置换) 算法。请逐步模拟并计算总的缺页次数 (冷启动载入计作缺页)。"
            "请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "7",
    },
    {
        "id": "Q3_PAGETABLE_INDEX",
        "label": "二级页表 一级索引",
        "prompt": (
            "题目: 32 位系统, 页大小 4KB, 采用二级页表结构, 虚拟地址高 10 位做一级索引、"
            "接着 10 位做二级索引、末 12 位做页内偏移。给定虚拟地址 0x00801234, 请问它的"
            "一级页表索引 (十进制) 是多少。请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "2",
    },
    {
        "id": "Q4_TCP_CWND",
        "label": "TCP 慢启动 cwnd 计算",
        "prompt": (
            "题目: TCP 使用慢启动, 初始 cwnd=1 MSS, ssthresh=16 MSS, 全程无丢包。"
            "经过 5 个 RTT 之后, cwnd 等于多少个 MSS? "
            "(提示: cwnd 达到 ssthresh 后进入拥塞避免阶段, 每 RTT 线性 +1 MSS)。"
            "请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "17",
    },
    {
        "id": "Q5_SSTF",
        "label": "SSTF 磁盘调度 寻道总距离",
        "prompt": (
            "题目: 磁头当前位置 100, 请求序列 [180, 50, 40, 184, 11, 41, 130, 90, 60], "
            "使用最短寻道时间优先 (SSTF) 算法。请计算磁头走完所有请求的寻道距离总和。"
            "请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "262",
    },
    {
        "id": "Q6_HUFFMAN",
        "label": "哈夫曼树 WPL",
        "prompt": (
            "题目: 权值集合 {2, 3, 5, 7, 11} 构造哈夫曼树, 求带权路径长度 WPL。"
            "请在回答最后一行严格输出: 最终答案: <数字>"
        ),
        "answer": "60",
    },
]


# --------- 调用 & 判分 ---------

ANSWER_RE = re.compile(r"最终答案\s*[:：]\s*([\-\d\.]+)")


def extract_answer(text: str) -> Optional[str]:
    """从模型输出里抽最终答案。
    容忍几种变体: 最终答案: 10 / 最终答案：10 / 最终答案: 10 次 / **最终答案**: 10
    """
    m = ANSWER_RE.search(text)
    if m:
        return m.group(1).strip().rstrip(".")
    # 退化: 取最后一行里的第一个数字
    for line in reversed(text.strip().splitlines()):
        nums = re.findall(r"[\-]?\d+", line)
        if nums:
            return nums[-1]
    return None


def is_correct(predicted: Optional[str], expected: str) -> bool:
    if predicted is None:
        return False
    try:
        return float(predicted) == float(expected)
    except ValueError:
        return predicted.strip() == expected.strip()


async def call_model_stream(
    client: httpx.AsyncClient, model: str, question: dict
) -> dict:
    """流式调用, 记录首字延迟 + 总时长 + 完整文本。"""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": question["prompt"]}],
        "stream": True,
        "max_tokens": 2048,
        "temperature": 0.3,
    }
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

    t0 = time.time()
    first_token_sec: Optional[float] = None
    chunks: list[str] = []
    status = 0
    err = None

    try:
        async with client.stream(
            "POST", f"{BASE_URL}/chat/completions",
            json=payload, headers=headers, timeout=HARD_TIMEOUT,
        ) as resp:
            status = resp.status_code
            if status != 200:
                body = await resp.aread()
                err = body.decode("utf-8", errors="replace")[:300]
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
                        if first_token_sec is None:
                            first_token_sec = time.time() - t0
                        chunks.append(piece)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    total_sec = time.time() - t0
    text = "".join(chunks)
    predicted = extract_answer(text) if text else None
    return {
        "status": status,
        "err": err,
        "first_token_sec": round(first_token_sec, 2) if first_token_sec else None,
        "total_sec": round(total_sec, 2),
        "text": text,
        "predicted": predicted,
        "correct": is_correct(predicted, question["answer"]),
        "over_budget": total_sec > UX_BUDGET_SEC,
    }


async def bench_model(client: httpx.AsyncClient, model_info: dict) -> list[dict]:
    out = []
    for q in QUESTIONS:
        print(f"  [{model_info['id']}] -> {q['id']} ...", flush=True)
        r = await call_model_stream(client, model_info["id"], q)
        tag_err = f" ERR: {r['err'][:80]}" if r.get("err") else ""
        mark = "✓" if r["correct"] else "✗"
        over = " (⚠超 UX 预算)" if r["over_budget"] else ""
        print(
            f"    {mark} pred={r['predicted']!r} exp={q['answer']!r}"
            f"  first={r['first_token_sec']}s  total={r['total_sec']}s{over}{tag_err}",
            flush=True,
        )
        out.append({
            "question_id": q["id"],
            "question_label": q["label"],
            "expected": q["answer"],
            **r,
        })
    return out


def build_report(all_results: dict[str, list[dict]]) -> str:
    """构建汇总 markdown 表。"""
    lines = []
    lines.append("\n" + "=" * 80)
    lines.append(" 汇总 (正确率 / 平均首字延迟 / 平均总时长 / UX 超标次数)")
    lines.append("=" * 80)
    header = f"{'model':<46} {'acc':>6} {'first':>8} {'total':>8} {'over':>5}"
    lines.append(header)
    lines.append("-" * len(header))

    summary = []
    for model, results in all_results.items():
        valid = [r for r in results if r["status"] == 200 and r["text"]]
        correct = sum(1 for r in results if r["correct"])
        acc = f"{correct}/{len(results)}"

        first_samples = [r["first_token_sec"] for r in valid if r["first_token_sec"] is not None]
        total_samples = [r["total_sec"] for r in valid]
        avg_first = sum(first_samples) / len(first_samples) if first_samples else None
        avg_total = sum(total_samples) / len(total_samples) if total_samples else None
        over = sum(1 for r in results if r["over_budget"])

        summary.append({
            "model": model,
            "acc": correct / len(results),
            "avg_first": avg_first,
            "avg_total": avg_total,
            "over": over,
        })

        avg_first_s = f"{avg_first:.2f}s" if avg_first is not None else "n/a"
        avg_total_s = f"{avg_total:.2f}s" if avg_total is not None else "n/a"
        lines.append(
            f"{model:<46} {acc:>6} {avg_first_s:>8} {avg_total_s:>8} {over:>5}"
        )

    # 排序推荐
    lines.append("\n--- 按 (准确率 - UX 超标惩罚) 排序 ---")
    summary.sort(key=lambda s: (-s["acc"], (s["avg_first"] or 99), s["over"]))
    for i, s in enumerate(summary, 1):
        lines.append(
            f"  #{i}  {s['model']}  acc={s['acc']*100:.0f}%"
            f"  first={s['avg_first']:.2f}s  total={s['avg_total']:.2f}s  over={s['over']}"
            if s["avg_first"] is not None
            else f"  #{i}  {s['model']}  acc={s['acc']*100:.0f}%  (无有效响应)"
        )
    return "\n".join(lines)


async def main() -> None:
    if not API_KEY:
        print("[FATAL] DASHSCOPE_API_KEY 没读到, 检查 .env")
        sys.exit(1)

    print(f"BASE_URL = {BASE_URL}")
    print(f"UX 预算 = {UX_BUDGET_SEC}s, 硬超时 = {HARD_TIMEOUT}s")
    print(f"候选模型 {len(MODELS)} 个 x 题目 {len(QUESTIONS)} 道 = {len(MODELS)*len(QUESTIONS)} 次调用\n")

    all_results: dict[str, list[dict]] = {}

    async with httpx.AsyncClient() as client:
        for i, mi in enumerate(MODELS, 1):
            print(f"\n[{i}/{len(MODELS)}] {mi['id']}  ({mi['family']} / {mi['tier']})")
            try:
                results = await bench_model(client, mi)
            except Exception as e:
                print(f"  FATAL: {e}")
                results = []
            all_results[mi["id"]] = results

    # 保存
    out_dir = Path(__file__).parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "benchmark_models_results.json"
    out_path.write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n明细写入: {out_path}")

    print(build_report(all_results))


if __name__ == "__main__":
    asyncio.run(main())
