"""
OCR benchmark: 同一页 408 真题 PDF 分别用 MinerU API 和 Qwen2.5-VL 跑一遍,
输出两份 Markdown 到 data/ocr_output/ 供人工 diff.

用法:
    python -m scripts.ocr_benchmark --pdf "408计算机统考历年真题/2009-2025计算机408统考真题/2023年计算机408统考真题.pdf" --page 8

page 为 1-indexed。会自动抽出该页为临时单页 PDF 上传给 MinerU,
同时渲染为 PNG 给 Qwen2.5-VL。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import httpx
import pypdf
import fitz  # PyMuPDF

# 让脚本可以直接读 backend/.env
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402


settings = get_settings()
PROJECT_ROOT = BACKEND_DIR.parent
OUTPUT_DIR = BACKEND_DIR / "data" / "ocr_output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------------------------------------------
# PDF 预处理
# -----------------------------------------------------------------------------
def extract_single_page_pdf(pdf_path: Path, page_num_1indexed: int) -> Path:
    """抽取指定页为独立单页 PDF,返回临时文件路径。"""
    reader = pypdf.PdfReader(str(pdf_path))
    total = len(reader.pages)
    if page_num_1indexed < 1 or page_num_1indexed > total:
        raise ValueError(f"页码越界: {page_num_1indexed}, 总页数 {total}")

    writer = pypdf.PdfWriter()
    writer.add_page(reader.pages[page_num_1indexed - 1])

    out = OUTPUT_DIR / f"_page_{page_num_1indexed}.pdf"
    with open(out, "wb") as f:
        writer.write(f)
    return out


def render_page_to_png(pdf_path: Path, page_num_1indexed: int, dpi: int = 200) -> bytes:
    """渲染 PDF 指定页为 PNG bytes,供 VLM 使用。"""
    doc = fitz.open(str(pdf_path))
    page = doc[page_num_1indexed - 1]
    pix = page.get_pixmap(dpi=dpi)
    png = pix.tobytes("png")
    doc.close()
    return png


# -----------------------------------------------------------------------------
# MinerU API
# -----------------------------------------------------------------------------
def ocr_with_mineru(single_page_pdf: Path, poll_interval: float = 3.0, timeout: float = 300) -> tuple[str, float]:
    """调 MinerU 官方 API,返回 (markdown 文本, 耗时秒)。

    流程:
      1. POST /file-urls/batch 申请上传 URL
      2. PUT 上传 PDF
      3. 轮询 GET /extract-results/batch/{batch_id}
      4. 下载 full.zip 解压取 full.md
    """
    start = time.time()
    token = settings.MINERU_API_TOKEN
    if not token:
        raise RuntimeError("MINERU_API_TOKEN 未配置")
    base = settings.MINERU_BASE_URL.rstrip("/")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # 1. 申请上传 URL
    data_id = f"ocr_bench_{int(time.time())}"
    resp = httpx.post(
        f"{base}/file-urls/batch",
        headers=headers,
        json={
            "enable_formula": True,
            "enable_table": True,
            "language": "ch",
            "files": [{"name": single_page_pdf.name, "is_ocr": True, "data_id": data_id}],
        },
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("code") != 0 and body.get("code") != 200:
        raise RuntimeError(f"MinerU 申请上传 URL 失败: {body}")
    data = body["data"]
    batch_id = data["batch_id"]
    upload_url = data["file_urls"][0]
    print(f"[MinerU] batch_id={batch_id}")

    # 2. 上传
    with open(single_page_pdf, "rb") as f:
        up = httpx.put(upload_url, content=f.read(), timeout=60)
    up.raise_for_status()
    print(f"[MinerU] 上传完成, 开始轮询解析结果...")

    # 3. 轮询
    zip_url: str | None = None
    while time.time() - start < timeout:
        r = httpx.get(
            f"{base}/extract-results/batch/{batch_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        r.raise_for_status()
        rb = r.json()
        extract = rb.get("data", {}).get("extract_result", [])
        if extract:
            item = extract[0]
            state = item.get("state")
            print(f"[MinerU] state={state}")
            if state == "done":
                zip_url = item.get("full_zip_url")
                break
            if state == "failed":
                raise RuntimeError(f"MinerU 解析失败: {item.get('err_msg')}")
        time.sleep(poll_interval)
    else:
        raise TimeoutError(f"MinerU 轮询超时 {timeout}s")

    if not zip_url:
        raise RuntimeError("MinerU 未返回 full_zip_url")

    # 4. 下载 zip 取 md
    z = httpx.get(zip_url, timeout=60)
    z.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
        md_name = next((n for n in zf.namelist() if n.endswith(".md")), None)
        if not md_name:
            raise RuntimeError(f"MinerU zip 中没有 md 文件, 包含: {zf.namelist()}")
        md = zf.read(md_name).decode("utf-8")

    return md, time.time() - start


# -----------------------------------------------------------------------------
# Qwen2.5-VL via SiliconFlow
# -----------------------------------------------------------------------------
QWEN_VL_PROMPT = """你是一个 PDF OCR 助手。请把这一页 408 计算机考研真题的内容转成 Markdown。

要求:
1. 保留原有题目编号(如 21、22 或 二、1.)
2. 选项题保留 A. B. C. D. 格式,每个选项换行
3. 数学/协议公式用 LaTeX 包裹,行内用 $...$,块级用 $$...$$
4. 表格用 Markdown 表格语法
5. 图片/电路图用文字描述概述 (例如: [图: 一个包含三台主机的星型拓扑])
6. 不要添加原文没有的解释,不要省略题目
7. 直接输出 Markdown,不要用 ```markdown 包裹"""


def ocr_with_qwen_vl(page_png: bytes, model: str = "Qwen/Qwen2.5-VL-72B-Instruct") -> tuple[str, float]:
    """调硅基流动上的 Qwen2.5-VL,返回 (markdown, 耗时秒)。"""
    start = time.time()
    key = settings.SILICONFLOW_API_KEY
    if not key:
        raise RuntimeError("SILICONFLOW_API_KEY 未配置")

    b64 = base64.b64encode(page_png).decode()
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": QWEN_VL_PROMPT},
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": 8192,
    }
    r = httpx.post(
        f"{settings.SILICONFLOW_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=180,
    )
    r.raise_for_status()
    body = r.json()
    md = body["choices"][0]["message"]["content"]
    usage = body.get("usage", {})
    elapsed = time.time() - start
    print(f"[Qwen-VL] tokens={usage}, 耗时 {elapsed:.1f}s")
    return md, elapsed


# -----------------------------------------------------------------------------
# main
# -----------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True, help="PDF 相对/绝对路径 (相对项目根)")
    parser.add_argument("--page", type=int, required=True, help="1-indexed 页码")
    parser.add_argument("--skip-mineru", action="store_true")
    parser.add_argument("--skip-qwen", action="store_true")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.is_absolute():
        pdf_path = (PROJECT_ROOT / args.pdf).resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    print(f"PDF: {pdf_path}")
    print(f"页码: {args.page}")

    single = extract_single_page_pdf(pdf_path, args.page)
    print(f"已抽出单页 PDF: {single}")

    png = render_page_to_png(pdf_path, args.page, dpi=200)
    png_path = OUTPUT_DIR / f"_page_{args.page}.png"
    png_path.write_bytes(png)
    print(f"已渲染页图: {png_path} ({len(png)/1024:.1f} KB)")

    stem = f"{pdf_path.stem}_p{args.page}"
    summary: dict = {"pdf": str(pdf_path), "page": args.page}

    if not args.skip_mineru:
        try:
            md, sec = ocr_with_mineru(single)
            out = OUTPUT_DIR / f"{stem}.mineru.md"
            out.write_text(md, encoding="utf-8")
            summary["mineru"] = {"elapsed_sec": round(sec, 2), "chars": len(md), "output": str(out)}
            print(f"[MinerU] 完成 {sec:.1f}s, {len(md)} 字符 → {out}")
        except Exception as e:
            summary["mineru_error"] = str(e)
            print(f"[MinerU] 失败: {e}")

    if not args.skip_qwen:
        try:
            md, sec = ocr_with_qwen_vl(png)
            out = OUTPUT_DIR / f"{stem}.qwen_vl.md"
            out.write_text(md, encoding="utf-8")
            summary["qwen_vl"] = {"elapsed_sec": round(sec, 2), "chars": len(md), "output": str(out)}
            print(f"[Qwen-VL] 完成 {sec:.1f}s, {len(md)} 字符 → {out}")
        except Exception as e:
            summary["qwen_vl_error"] = str(e)
            print(f"[Qwen-VL] 失败: {e}")

    summary_path = OUTPUT_DIR / f"{stem}.summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n汇总: {summary_path}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
