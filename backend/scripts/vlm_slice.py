"""
直接把 PDF 每页渲染为图, 一次性多图喂给 Qwen2.5-VL-72B,
让它清洗+切题输出 questions JSON。跳过 OCR 中间层。

用法:
    python -m scripts.vlm_slice --year 2023
    python -m scripts.vlm_slice --year 2023 --mode per-page   # 按页调用(兜底)
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
from pathlib import Path

import httpx
import fitz  # PyMuPDF

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402

settings = get_settings()
PROJECT_ROOT = BACKEND_DIR.parent
PDF_DIR = PROJECT_ROOT / "408计算机统考历年真题" / "2009-2025计算机408统考真题"
OCR_DIR = BACKEND_DIR / "data" / "ocr_output"
OUT_DIR = BACKEND_DIR / "data" / "questions_raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)


SYSTEM_PROMPT = """你是 408 计算机考研真题结构化专家。我会把 {year} 年 408 真题的 PDF 页图 (共 {npages} 页) 全部发给你, 同时附上 MinerU OCR 的参考文本 (可能有错误, 仅作辅助)。请以图为准, OCR 为辅, 切题并清洗。

408 科目划分 (按题号):
- 01-11 数据结构 (ds)
- 12-23 计算机组成原理 (co)
- 24-33 操作系统 (os)
- 34-40 计算机网络 (cn)
- 41-42 综合题数据结构 (ds)
- 43-44 综合题组成原理 (co)
- 45-46 综合题操作系统 (os)
- 47 综合题计算机网络 (cn)
(年份略有差异, 以实际题号为准)

任务:
1. 识别每道题 (01-40 单选, 41-47 综合题)
2. 题干用标准 Markdown + LaTeX 输出:
   - 公式用 $...$ (行内) 或 $$...$$ (块级), 不要装饰符号
   - 代码片段用 ```c / ```cpp 代码块
   - 表格 (如进程调度表、磁盘块分配表) 必须转成 Markdown 表格完整放入 stem, 不得丢失
3. **【关键】题干中的罗马数字枚举项必须保留**:
   很多题题干末尾有 "I. xxx  II. yyy  III. zzz  IV. www" 这种枚举, 选项 A/B/C/D 会引用 (例如 "A. 仅 I、III")。
   必须把这些罗马枚举原样保留到 stem 末尾, 不要当作格式冗余省略! 否则选项无意义。
4. 选项 A/B/C/D 各为独立字段, 不包含题干中的罗马枚举
5. 题目配图用 "[图: 简要描述]" 放在 stem 合适位置, image_desc 同时填写
6. page_idx 必须填该题在 PDF 中实际所在页码 (第 1 张图是 page 1, 第 2 张图是 page 2, ...)
7. 综合题 (41-47) options 留空 {{}}, stem 保留整题含所有小问 (1)(2)(3)(4) 以及所有给定的代码、表格、数据

输出严格 JSON, 不要 markdown 代码块包裹, 不要任何其他文字:
{{
  "questions": [
    {{
      "year": {year},
      "number": "01",
      "subject": "ds",
      "type": "single_choice",
      "stem": "...",
      "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
      "has_image": false,
      "image_desc": null,
      "page_idx": 1,
      "needs_review": false,
      "review_reasons": []
    }}
  ]
}}

如果某题你看不清 (图模糊/公式断裂), 把 needs_review 设为 true 并说明原因。"""


def render_pdf_pages(pdf_path: Path, dpi: int = 180) -> list[bytes]:
    doc = fitz.open(str(pdf_path))
    pages = []
    for i in range(len(doc)):
        pix = doc[i].get_pixmap(dpi=dpi)
        pages.append(pix.tobytes("png"))
    doc.close()
    return pages


def load_mineru_text(year: str) -> str | None:
    """读取该年 MinerU 的 full.md 作为参考文本。"""
    md = OCR_DIR / year / "full.md"
    if md.exists():
        return md.read_text(encoding="utf-8")
    return None


def build_image_message(pngs: list[bytes], prompt_text: str, mineru_text: str | None = None) -> list[dict]:
    content = []
    for png in pngs:
        b64 = base64.b64encode(png).decode()
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
    if mineru_text:
        content.append({
            "type": "text",
            "text": f"--- MinerU OCR 参考文本 (可能有错, 仅辅助) ---\n{mineru_text}\n--- 参考文本结束 ---\n",
        })
    content.append({"type": "text", "text": prompt_text})
    return [{"role": "user", "content": content}]


def call_qwen_vl(messages: list[dict], model: str = "Qwen/Qwen2.5-VL-72B-Instruct", max_tokens: int = 16384) -> tuple[str, dict, float]:
    """流式调用, 实时打印进度 (每 50 字符一次心跳 + 剩余时间估计)。"""
    start = time.time()
    url = f"{settings.SILICONFLOW_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.SILICONFLOW_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "stream": True,
    }
    chunks: list[str] = []
    usage: dict = {}
    last_print = time.time()
    total_chars = 0
    print("  [流式] 连接中...", flush=True)

    with httpx.stream("POST", url, headers=headers, json=payload, timeout=600) as r:
        r.raise_for_status()
        first_token_at: float | None = None
        for line in r.iter_lines():
            if not line or not line.startswith("data: "):
                continue
            data = line[6:].strip()
            if data == "[DONE]":
                break
            try:
                evt = json.loads(data)
            except json.JSONDecodeError:
                continue
            delta = evt.get("choices", [{}])[0].get("delta", {})
            piece = delta.get("content", "")
            if piece:
                if first_token_at is None:
                    first_token_at = time.time()
                    print(f"  [流式] 首 token {first_token_at - start:.1f}s 到达, 开始接收...", flush=True)
                chunks.append(piece)
                total_chars += len(piece)
                now = time.time()
                if now - last_print >= 2.0:
                    elapsed = now - start
                    speed = total_chars / max(now - first_token_at, 0.1)
                    print(f"  [{elapsed:5.1f}s] 已接收 {total_chars} 字符, 速度 {speed:.0f} 字/s", flush=True)
                    last_print = now
            if evt.get("usage"):
                usage = evt["usage"]

    text = "".join(chunks)
    elapsed = time.time() - start
    print(f"  [流式] 完成, 共 {total_chars} 字符, 耗时 {elapsed:.1f}s", flush=True)
    return text, usage, elapsed


def strip_json_fence(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    return s.strip()


def find_pdf_for_year(year: str) -> Path:
    matches = list(PDF_DIR.glob(f"{year}*.pdf"))
    if not matches:
        raise FileNotFoundError(f"{year} 年 PDF 未找到")
    return matches[0]


def process_year_all_in_one(year: str) -> dict:
    pdf = find_pdf_for_year(year)
    print(f"[{year}] PDF: {pdf.name}")
    pngs = render_pdf_pages(pdf)
    total_bytes = sum(len(p) for p in pngs)
    print(f"[{year}] 渲染 {len(pngs)} 页, 共 {total_bytes/1024/1024:.2f} MB")

    prompt = SYSTEM_PROMPT.format(year=year, npages=len(pngs))
    mineru_text = load_mineru_text(year)
    if mineru_text:
        print(f"[{year}] MinerU 参考文本: {len(mineru_text)} 字符")
    else:
        print(f"[{year}] 未找到 MinerU 参考文本, 仅用图")
    messages = build_image_message(pngs, prompt, mineru_text)
    print(f"[{year}] 调用 Qwen2.5-VL-72B (多图 + MinerU 参考)...")

    text, usage, elapsed = call_qwen_vl(messages, max_tokens=16384)
    print(f"[{year}] 耗时 {elapsed:.1f}s, tokens={usage}")

    raw_path = OUT_DIR / f"{year}_vlm_raw.txt"
    raw_path.write_text(text, encoding="utf-8")

    cleaned = strip_json_fence(text)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as e:
        print(f"[{year}] JSON 解析失败: {e}")
        print(f"原始输出保存在 {raw_path}, 请人工检查")
        return {"year": year, "error": str(e), "raw_path": str(raw_path)}

    out_path = OUT_DIR / f"{year}_questions.json"
    out_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
    qcount = len(parsed.get("questions", []))
    flagged = sum(1 for q in parsed.get("questions", []) if q.get("needs_review"))
    print(f"[{year}] 切题 {qcount} 道, 其中 {flagged} 道标记 needs_review")
    print(f"[{year}] 输出: {out_path}")
    return {"year": year, "questions": qcount, "flagged": flagged, "elapsed_sec": round(elapsed, 1), "tokens": usage, "output": str(out_path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", required=True)
    parser.add_argument("--mode", choices=["all-in-one", "per-page"], default="all-in-one")
    args = parser.parse_args()
    if args.mode != "all-in-one":
        raise NotImplementedError("per-page 模式待实现, 先试 all-in-one")
    result = process_year_all_in_one(args.year)
    print("\n汇总:")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
