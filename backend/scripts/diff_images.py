"""核对 MinerU content_list.json 中的图片 vs cascade json 中 has_image=true 的题号。

用法:
  python -m scripts.diff_images 2016
  python -m scripts.diff_images  # 全年份
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
OCR_DIR = BACKEND / "data" / "ocr_output"
Q_DIR = BACKEND / "data" / "questions_raw"


def load_mineru_images(year: str) -> list[dict]:
    """返回 [{img_path, page_idx, nearby_text}] 列表。"""
    year_dir = OCR_DIR / year
    cl = next(year_dir.glob("*_content_list.json"), None)
    if not cl:
        return []
    items = json.loads(cl.read_text(encoding="utf-8"))
    out = []
    for i, it in enumerate(items):
        if it.get("type") != "image":
            continue
        # 往前找最近的一段 text 作为上下文 (帮助定位题号)
        before = ""
        for j in range(i - 1, max(i - 6, -1), -1):
            t = items[j].get("text") or ""
            if t.strip():
                before = t.strip().replace("\n", " ")[:120]
                break
        after = ""
        for j in range(i + 1, min(i + 5, len(items))):
            t = items[j].get("text") or ""
            if t.strip():
                after = t.strip().replace("\n", " ")[:80]
                break
        caption = " / ".join(it.get("image_caption") or [])
        out.append({
            "img": Path(it["img_path"]).name,
            "page_idx": it.get("page_idx"),
            "caption": caption,
            "before": before,
            "after": after,
        })
    return out


NUM_RE = re.compile(r"(?:^|[^0-9])(\d{1,2})\s*[.．、]")


def guess_number(before: str) -> str | None:
    """从上下文前文里粗略猜题号。"""
    m = NUM_RE.search(before)
    return m.group(1).zfill(2) if m else None


def load_cascade(year: str, kind: str = "questions") -> list[dict]:
    f = (BACKEND / "data" / f"{kind}_raw" / f"{year}_{kind}_cascade.json")
    if not f.exists():
        return []
    data = json.loads(f.read_text(encoding="utf-8"))
    key = "questions" if kind == "questions" else "explanations"
    return data.get(key, [])


def check_year(year: str) -> None:
    print(f"\n===== {year} =====")
    imgs = load_mineru_images(year)
    qs = load_cascade(year, "questions")
    has_img_q = {q["number"]: q for q in qs if q.get("has_image")}
    print(f"MinerU images = {len(imgs)}; cascade has_image=true 题 = {len(has_img_q)}")
    print(f"cascade 标 has_image=true 的题号: {sorted(has_img_q)}")
    print()
    print("MinerU 图清单 (图名 / page / 前文 / 猜题号):")
    mineru_guess: list[tuple[str, str | None]] = []
    for im in imgs:
        g = guess_number(im["before"])
        mineru_guess.append((im["img"][:12], g))
        print(f"  {im['img'][:12]}  p{im['page_idx']:<2}  guess={g}  caption={im['caption'][:30]}")
        print(f"      before: {im['before']}")
    mineru_nums = {g for _, g in mineru_guess if g}
    cascade_nums = set(has_img_q)
    only_mineru = mineru_nums - cascade_nums
    only_cascade = cascade_nums - mineru_nums
    print()
    print(f"仅 MinerU 识别出图 (cascade 标 false) 的题号: {sorted(only_mineru)}")
    print(f"仅 cascade 标 has_image (MinerU 未检出) 的题号: {sorted(only_cascade)}")


def main() -> None:
    if len(sys.argv) > 1:
        years = sys.argv[1:]
    else:
        years = [str(y) for y in range(2009, 2026)]
    for y in years:
        try:
            check_year(y)
        except Exception as e:
            print(f"{y} error: {e}")


if __name__ == "__main__":
    main()
