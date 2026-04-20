"""
真题 JSON 读取与内存缓存。

数据源：backend/data/questions_raw/{year}_questions_cascade.json
答案 sidecar（可选）：backend/data/questions_raw/{year}_answers.json
    结构：{"year":2023,"answers":{"01":{"answer":"D","score":2},...}}

首次启动全量读入内存（~10 年 × 47 题，极小），后续热更新可调 reload()。
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "questions_raw"

_YEAR_RE = re.compile(r"^(\d{4})_questions(?:_cascade)?\.json$")
_ANS_RE = re.compile(r"^(\d{4})_answers\.json$")

_lock = threading.RLock()
_cache: dict[str, Any] = {
    "by_year": {},      # year:int -> {"meta":..., "questions":[...]}
    "flat": [],         # 扁平列表，便于筛选
}


def _merge_answers(year: int, questions: list[dict]) -> None:
    """如果存在 {year}_answers.json，合并 answer/score 到题目字段。"""
    ans_path = DATA_DIR / f"{year}_answers.json"
    if not ans_path.exists():
        return
    try:
        data = json.loads(ans_path.read_text(encoding="utf-8"))
        mapping = data.get("answers", {})
    except Exception:
        return
    for q in questions:
        entry = mapping.get(q.get("number"))
        if not entry:
            continue
        if "answer" in entry and not q.get("correct_answer"):
            q["correct_answer"] = entry["answer"]
        if "score" in entry and not q.get("score"):
            q["score"] = entry["score"]
        if "explanation_hint" in entry:
            q["explanation_hint"] = entry["explanation_hint"]
        if "reference_answer" in entry:
            q["reference_answer"] = entry["reference_answer"]


def _load_all() -> None:
    """全量扫描 data 目录。cascade 版优先，保留单一版本。"""
    by_year: dict[int, dict] = {}
    if not DATA_DIR.exists():
        _cache["by_year"] = {}
        _cache["flat"] = []
        return
    # 按文件名优先级：_cascade.json > _questions.json
    files = sorted(os.listdir(DATA_DIR))
    selected: dict[int, Path] = {}
    for fname in files:
        m = _YEAR_RE.match(fname)
        if not m:
            continue
        year = int(m.group(1))
        path = DATA_DIR / fname
        # cascade 版本优先
        if fname.endswith("_cascade.json") or year not in selected:
            selected[year] = path
    for year, path in sorted(selected.items()):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[real_exam] load {path} failed: {e}")
            continue
        questions = data.get("questions", [])
        _merge_answers(year, questions)
        by_year[year] = {
            "year": year,
            "pdf": data.get("pdf"),
            "source": data.get("source", "cascade_direct_read"),
            "question_count": len(questions),
            "questions": questions,
        }
    flat: list[dict] = []
    for year, blk in by_year.items():
        for q in blk["questions"]:
            if "year" not in q:
                q["year"] = year
            flat.append(q)
    _cache["by_year"] = by_year
    _cache["flat"] = flat


def ensure_loaded() -> None:
    with _lock:
        if not _cache["by_year"]:
            _load_all()


def reload() -> dict:
    with _lock:
        _load_all()
        return {"years": sorted(_cache["by_year"].keys()), "total": len(_cache["flat"])}


def list_years() -> list[int]:
    ensure_loaded()
    return sorted(_cache["by_year"].keys())


def year_summary() -> list[dict]:
    ensure_loaded()
    out = []
    for y in sorted(_cache["by_year"].keys()):
        blk = _cache["by_year"][y]
        subjects: dict[str, int] = {}
        for q in blk["questions"]:
            subjects[q.get("subject", "?")] = subjects.get(q.get("subject", "?"), 0) + 1
        answered = sum(1 for q in blk["questions"] if q.get("correct_answer"))
        out.append({
            "year": y,
            "question_count": blk["question_count"],
            "answered_count": answered,
            "subjects": subjects,
        })
    return out


def filter_questions(
    year: int | None = None,
    subject: str | None = None,
    qtype: str | None = None,
    needs_review: bool | None = None,
) -> list[dict]:
    ensure_loaded()
    out = []
    for q in _cache["flat"]:
        if year is not None and q.get("year") != year:
            continue
        if subject and q.get("subject") != subject:
            continue
        if qtype and q.get("type") != qtype:
            continue
        if needs_review is not None and bool(q.get("needs_review")) != needs_review:
            continue
        out.append(q)
    return out


def get_question(year: int, number: str) -> dict | None:
    ensure_loaded()
    blk = _cache["by_year"].get(year)
    if not blk:
        return None
    for q in blk["questions"]:
        if q.get("number") == number:
            return q
    return None
