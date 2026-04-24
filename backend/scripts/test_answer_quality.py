"""答疑质量冒烟测试脚本

用法: python -m scripts.test_answer_quality

做的事:
1. 探测后端健康, 数据状态 (real_exam / quiz.questions / knowledge_chunks)
2. 跑一组典型问题 (通用概念 / 带 question_id 锚定 / 相似题检索 / 计算推理)
3. 打印答案 + 工具调用 + 耗时, 便于人工打分

不做 auth, 使用匿名路径 /agent/chat (get_current_user_id_optional). 错题/笔记工具会返回空, OK.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
HEALTH = "http://127.0.0.1:8000/health"


def sep(title: str) -> None:
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)


async def probe_data_state(client: httpx.AsyncClient) -> dict:
    """探测数据层现状。"""
    out: dict = {}

    # real_exam (JSON 直读)
    try:
        r = await client.get(f"{BASE}/real-exam/years")
        r.raise_for_status()
        years = r.json()
        out["real_exam_years"] = len(years)
        out["real_exam_total_q"] = sum(y["question_count"] for y in years)
        out["real_exam_answered"] = sum(y["answered_count"] for y in years)
    except Exception as e:
        out["real_exam_error"] = str(e)

    # quiz.questions (DB)
    try:
        r = await client.get(f"{BASE}/quiz/questions?page=1&page_size=1")
        r.raise_for_status()
        data = r.json()
        out["quiz_questions_total"] = data.get("total", 0)
        if data.get("items"):
            out["quiz_first_question_id"] = data["items"][0]["id"]
    except Exception as e:
        out["quiz_questions_error"] = str(e)

    # knowledge tree
    try:
        r = await client.get(f"{BASE}/quiz/knowledge-points")
        r.raise_for_status()
        out["knowledge_points_count"] = len(r.json())
    except Exception as e:
        out["knowledge_points_error"] = str(e)

    # RAG 冒烟 (语义检索"栈")
    try:
        r = await client.post(
            f"{BASE}/rag/search",
            json={"query": "栈的出栈序列", "top_k": 3},
            timeout=60.0,
        )
        r.raise_for_status()
        data = r.json()
        out["rag_total_found"] = data.get("total_found", 0)
        if data.get("results"):
            top = data["results"][0]
            out["rag_top_score"] = round(top.get("score", 0), 4)
            out["rag_top_doc_type"] = top.get("doc_type")
    except Exception as e:
        out["rag_error"] = str(e)

    return out


async def ask(
    client: httpx.AsyncClient,
    messages: list[dict],
    question_id: int | None = None,
) -> dict:
    payload: dict = {"messages": messages}
    if question_id is not None:
        payload["question_id"] = question_id

    t0 = time.time()
    r = await client.post(f"{BASE}/agent/chat", json=payload, timeout=300.0)
    elapsed = time.time() - t0
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text}
    return {
        "elapsed_sec": round(elapsed, 2),
        "status": r.status_code,
        "reply": data.get("reply", ""),
        "tool_calls": data.get("tool_calls", []),
    }


TEST_CASES: list[dict] = [
    {
        "label": "[通用概念] TCP 三次握手",
        "prompt": "简洁讲讲 TCP 三次握手, 每次握手的作用是什么",
        "expect": "应该直接用 LLM 知识回答, 不调工具; 清楚列出三次的 SYN/ACK 含义",
    },
    {
        "label": "[通用辨析] 进程 vs 线程",
        "prompt": "进程和线程的核心区别是什么? 尽量用对比表格",
        "expect": "对比清晰, 覆盖资源独立性/切换开销/通信方式/并发粒度",
    },
    {
        "label": "[算法原理] KMP next 数组",
        "prompt": "KMP 算法里 next 数组的含义, 以及怎么理解'最长相等前后缀'",
        "expect": "能把 next[i] 解释成 '模式串 [0..i-1] 的最长相等前后缀长度'",
    },
    {
        "label": "[计算推理] 页表大小",
        "prompt": "32 位系统 4KB 页, 每页表项 4 字节, 单级页表物理空间多大? 为什么要多级页表?",
        "expect": "正确算出 2^20 * 4B = 4MB; 说明单进程 4MB 连续物理内存成本, 多级按需分配",
    },
    {
        "label": "[相似题检索] 栈出栈序列",
        "prompt": "历年真题里关于'栈的出栈序列合法性判断'考过哪些? 给我几个代表性例子",
        "expect": "应调用 search_similar_questions, 返回几道不同年份的类似题",
    },
    {
        "label": "[组合: 概念 + 图示提示] 页面置换",
        "prompt": "LRU 和 OPT 的区别, 能不能用一个引用串示例对比?",
        "expect": "解释 LRU 是历史/OPT 是未来, 给一个引用串比如 1,2,3,4,1,2,5,1,2,3 对比缺页",
    },
    {
        "label": "[协议细节] TCP 拥塞控制",
        "prompt": "慢启动 / 拥塞避免 / 快重传 / 快恢复 四个阶段发生的条件和 cwnd 变化",
        "expect": "cwnd 初始值 + 指数增长阶段 + 线性增长阈值 + 快重传触发条件 + 减半",
    },
]


async def main() -> None:
    print(f"Backend: {BASE}")

    async with httpx.AsyncClient() as client:
        # health
        try:
            r = await client.get(HEALTH, timeout=5.0)
            print(f"health: {r.status_code} {r.json()}")
        except Exception as e:
            print(f"[FATAL] 后端不可达: {e}")
            sys.exit(1)

        # probe data
        sep("数据层现状探测")
        state = await probe_data_state(client)
        for k, v in state.items():
            print(f"  {k}: {v}")

        # run cases
        sep("答疑用例")
        results = []
        for i, case in enumerate(TEST_CASES, 1):
            print(f"\n--- {i}/{len(TEST_CASES)} {case['label']} ---")
            print(f"prompt: {case['prompt']}")
            print(f"expect: {case['expect']}")
            res = await ask(client, [{"role": "user", "content": case["prompt"]}])
            print(f"\n[{res['status']}] {res['elapsed_sec']}s")
            if res["tool_calls"]:
                print("工具调用:")
                for tc in res["tool_calls"]:
                    args_preview = json.dumps(tc.get("tool_args", {}), ensure_ascii=False)[:100]
                    print(f"  - {tc.get('tool_name')} args={args_preview}")
            else:
                print("工具调用: (无, 纯模型回答)")
            print("---- 回答 ----")
            print(res["reply"] or "(空)")
            print("---- end ----")
            results.append({"case": case["label"], **res})

        # also test a question_id-anchored case if DB has questions
        if state.get("quiz_first_question_id"):
            qid = state["quiz_first_question_id"]
            sep(f"答案锚定测试 (question_id={qid})")
            res = await ask(
                client,
                [{"role": "user", "content": "这道题为什么选这个答案? 详细讲一下"}],
                question_id=qid,
            )
            print(f"[{res['status']}] {res['elapsed_sec']}s")
            if res["tool_calls"]:
                for tc in res["tool_calls"]:
                    print(f"  tool: {tc.get('tool_name')}")
            print(res["reply"][:1500])
            results.append({"case": f"[锚定] qid={qid}", **res})

        # 保存结果
        out_path = Path(__file__).parent.parent / "data" / "quality_test_results.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n结果写入: {out_path}")

        # 汇总
        sep("汇总")
        total_time = sum(r["elapsed_sec"] for r in results)
        tool_used = sum(1 for r in results if r.get("tool_calls"))
        print(f"用例数: {len(results)}")
        print(f"总耗时: {total_time:.1f}s  平均 {total_time / len(results):.1f}s")
        print(f"触发工具调用的用例: {tool_used}/{len(results)}")


if __name__ == "__main__":
    asyncio.run(main())
