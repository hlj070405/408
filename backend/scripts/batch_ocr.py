"""
批量 OCR 2009-2025 所有 408 真题 PDF, 一次性提交给 MinerU API.

用法:
    python -m scripts.batch_ocr

输出目录结构:
    backend/data/ocr_output/
        2009/
            full.md
            images/xxx.jpg
        2010/
        ...
        batch_summary.json
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402

settings = get_settings()
PROJECT_ROOT = BACKEND_DIR.parent
PDF_DIR = PROJECT_ROOT / "408计算机统考历年真题" / "2009-2025计算机408统考真题"
OUT_DIR = BACKEND_DIR / "data" / "ocr_output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

YEAR_RE = re.compile(r"(\d{4})")


def extract_year(name: str) -> str:
    m = YEAR_RE.search(name)
    return m.group(1) if m else name


def collect_pdfs() -> list[Path]:
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"未在 {PDF_DIR} 找到 PDF")
    return pdfs


def submit_batch(pdfs: list[Path]) -> tuple[str, list[tuple[Path, str]]]:
    """一次 POST 申请所有文件的上传 URL, 返回 (batch_id, [(pdf_path, upload_url)])。"""
    token = settings.MINERU_API_TOKEN
    base = settings.MINERU_BASE_URL.rstrip("/")
    files_payload = [
        {"name": p.name, "is_ocr": True, "data_id": extract_year(p.name)}
        for p in pdfs
    ]
    resp = httpx.post(
        f"{base}/file-urls/batch",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "enable_formula": True,
            "enable_table": True,
            "language": "ch",
            "files": files_payload,
        },
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("code") not in (0, 200):
        raise RuntimeError(f"申请上传 URL 失败: {body}")
    data = body["data"]
    batch_id = data["batch_id"]
    urls = data["file_urls"]
    if len(urls) != len(pdfs):
        raise RuntimeError(f"返回 URL 数量不匹配: {len(urls)} vs {len(pdfs)}")
    return batch_id, list(zip(pdfs, urls))


def upload_all(pairs: list[tuple[Path, str]]) -> None:
    for pdf, url in pairs:
        print(f"  上传 {pdf.name} ...", flush=True)
        with open(pdf, "rb") as f:
            r = httpx.put(url, content=f.read(), timeout=120)
        r.raise_for_status()
    print("全部上传完成")


def poll_batch(batch_id: str, total: int, timeout: int = 1800, interval: float = 10.0) -> list[dict]:
    """轮询直到所有文件完成, 返回 extract_result 列表。"""
    token = settings.MINERU_API_TOKEN
    base = settings.MINERU_BASE_URL.rstrip("/")
    start = time.time()
    last_states: dict[str, str] = {}
    while time.time() - start < timeout:
        r = httpx.get(
            f"{base}/extract-results/batch/{batch_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        r.raise_for_status()
        body = r.json()
        items = body.get("data", {}).get("extract_result", [])
        state_summary: dict[str, int] = {}
        for it in items:
            s = it.get("state", "?")
            state_summary[s] = state_summary.get(s, 0) + 1
            last_states[it.get("file_name", "?")] = s
        done_cnt = state_summary.get("done", 0)
        failed_cnt = state_summary.get("failed", 0)
        elapsed = int(time.time() - start)
        print(f"  [{elapsed:4d}s] {state_summary} ({done_cnt}/{total})", flush=True)
        if done_cnt + failed_cnt >= total:
            return items
        time.sleep(interval)
    raise TimeoutError(f"轮询超时 {timeout}s, 最后状态: {last_states}")


def download_and_extract(items: list[dict]) -> dict:
    summary: dict = {}
    for it in items:
        name = it.get("file_name", "unknown")
        year = extract_year(name)
        state = it.get("state")
        info: dict = {"file": name, "state": state}
        if state != "done":
            info["error"] = it.get("err_msg")
            summary[year] = info
            print(f"  {year} 失败: {info['error']}")
            continue
        zip_url = it.get("full_zip_url")
        if not zip_url:
            info["error"] = "no zip url"
            summary[year] = info
            continue
        out_dir = OUT_DIR / year
        out_dir.mkdir(parents=True, exist_ok=True)
        z = httpx.get(zip_url, timeout=120)
        z.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
            zf.extractall(out_dir)
            md_files = [n for n in zf.namelist() if n.endswith(".md")]
        info["output_dir"] = str(out_dir)
        info["md_files"] = md_files
        summary[year] = info
        print(f"  {year} 解析完成, 解压到 {out_dir}")
    return summary


def main() -> None:
    if not settings.MINERU_API_TOKEN:
        raise RuntimeError("MINERU_API_TOKEN 未配置")

    pdfs = collect_pdfs()
    print(f"发现 {len(pdfs)} 份 PDF:")
    for p in pdfs:
        print(f"  - {p.name}")

    print("\n[1/4] 申请批量上传 URL...")
    batch_id, pairs = submit_batch(pdfs)
    print(f"batch_id = {batch_id}")

    print("\n[2/4] 上传文件...")
    upload_all(pairs)

    print(f"\n[3/4] 轮询解析结果 (batch_id={batch_id})...")
    items = poll_batch(batch_id, total=len(pdfs))

    print("\n[4/4] 下载并解压...")
    summary = download_and_extract(items)

    summary_path = OUT_DIR / "batch_summary.json"
    summary_path.write_text(
        json.dumps({"batch_id": batch_id, "results": summary}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n汇总: {summary_path}")
    ok = sum(1 for v in summary.values() if v.get("state") == "done")
    print(f"完成: {ok}/{len(pdfs)}")


if __name__ == "__main__":
    main()
