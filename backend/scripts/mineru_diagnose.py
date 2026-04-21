"""诊断: 单独提交 2016 PDF, 下载 zip 后列出全部文件 (不解压), 判断图片是否落在 zip 里."""
from __future__ import annotations

import io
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
PDF = PROJECT_ROOT / "408计算机统考历年真题" / "2009-2025计算机408统考真题" / "2016年计算机408统考真题.pdf"
OUT = BACKEND_DIR / "data" / "ocr_output" / "_diagnose_2016"
OUT.mkdir(parents=True, exist_ok=True)

TOKEN = settings.MINERU_API_TOKEN
BASE = settings.MINERU_BASE_URL.rstrip("/")
HEAD = {"Authorization": f"Bearer {TOKEN}"}


def main() -> None:
    assert TOKEN, "MINERU_API_TOKEN 未配置"
    assert PDF.exists(), f"缺少 PDF: {PDF}"

    print(f"[1] 申请 URL for {PDF.name}")
    r = httpx.post(
        f"{BASE}/file-urls/batch",
        headers={**HEAD, "Content-Type": "application/json"},
        json={
            "enable_formula": True,
            "enable_table": True,
            "language": "ch",
            "files": [{"name": PDF.name, "is_ocr": True, "data_id": "diag2016"}],
        },
        timeout=60,
    )
    r.raise_for_status()
    body = r.json()
    print(f"   resp: {body}")
    data = body["data"]
    batch_id = data["batch_id"]
    upload_url = data["file_urls"][0]

    print(f"[2] 上传 {PDF.name}")
    with open(PDF, "rb") as f:
        up = httpx.put(upload_url, content=f.read(), timeout=180)
    up.raise_for_status()

    print(f"[3] 轮询 batch_id={batch_id}")
    zip_url = None
    start = time.time()
    while time.time() - start < 1200:
        rr = httpx.get(f"{BASE}/extract-results/batch/{batch_id}", headers=HEAD, timeout=30)
        rr.raise_for_status()
        items = rr.json()["data"]["extract_result"]
        it = items[0]
        st = it.get("state")
        print(f"   [{int(time.time()-start):4d}s] state={st}")
        if st == "done":
            zip_url = it.get("full_zip_url")
            break
        if st == "failed":
            print(f"   failed: {it}")
            return
        time.sleep(8)
    assert zip_url, "未拿到 zip_url"
    print(f"[4] 下载 zip: {zip_url}")
    z = httpx.get(zip_url, timeout=180)
    z.raise_for_status()
    zip_path = OUT / "full.zip"
    zip_path.write_bytes(z.content)
    print(f"   保存: {zip_path} ({len(z.content)} bytes)")

    print("[5] zip 内容清单:")
    jpg_cnt = 0
    with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
        for n in zf.namelist():
            info = zf.getinfo(n)
            print(f"   {info.file_size:>10d}  {n}")
            if n.lower().endswith((".jpg", ".jpeg", ".png")):
                jpg_cnt += 1
        zf.extractall(OUT)
    print(f"[DONE] 图片数量: {jpg_cnt}; 解压到: {OUT}")


if __name__ == "__main__":
    main()
