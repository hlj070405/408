"""抽查 questions_raw JSON 的结构和关键字段。"""
import json
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
RAW = BACKEND / "data" / "questions_raw"

CHECKS = {
    "2018": ["11", "23", "24", "43", "46", "47"],
    "2020": ["07", "09", "14", "35", "41", "42", "47"],
    "2021": ["07", "08", "34", "41", "42", "43", "47"],
}

for yr, nums in CHECKS.items():
    d = json.load(open(RAW / f"{yr}_questions_cascade.json", "r", encoding="utf-8"))
    qs = {q["number"]: q for q in d["questions"]}
    print(f"==== {yr} 抽查 ====")
    for n in nums:
        q = qs.get(n)
        if not q:
            print(f"  题{n}: 缺失!")
            continue
        stem = q["stem"]
        roman = ("I." in stem) or ("II." in stem)
        has_code = "```" in stem
        has_table = "|" in stem and "---" in stem
        has_fig = "[图" in stem
        opt_cnt = len(q.get("options", {}))
        flags = []
        if roman: flags.append("roman")
        if has_code: flags.append("code")
        if has_table: flags.append("table")
        if has_fig: flags.append("fig")
        if q["needs_review"]: flags.append("REVIEW")
        print(f"  题{n} [{q['subject']}/{q['type']} opts={opt_cnt}] page={q['page_idx']} len={len(stem)} {' '.join(flags)}")
        print(f"    stem首120: {stem[:120]}")
        if q["review_reasons"]:
            print(f"    reasons: {q['review_reasons']}")
