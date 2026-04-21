"""渲染解析 PDF 到 pdf_pages_analysis/{year}/page_NN.png"""
from __future__ import annotations
import argparse
from pathlib import Path
import fitz

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
PDF_DIR = PROJECT_ROOT / "408计算机统考历年真题" / "2009-2025计算机408真题解析"
OUT_BASE = BACKEND_DIR / "data" / "pdf_pages_analysis"


def render(year: str, dpi: int = 150) -> None:
    matches = list(PDF_DIR.glob(f"{year}*.pdf"))
    if not matches:
        raise FileNotFoundError(year)
    pdf = matches[0]
    out_dir = OUT_BASE / year
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf))
    for i in range(len(doc)):
        p = out_dir / f"page_{i+1:02d}.png"
        doc[i].get_pixmap(dpi=dpi).save(str(p))
        print(f"{p} ({p.stat().st_size/1024:.1f} KB)")
    doc.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", required=True)
    ap.add_argument("--dpi", type=int, default=150)
    args = ap.parse_args()
    for y in args.years:
        render(y, args.dpi)
