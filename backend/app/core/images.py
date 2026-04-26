"""题目图片工具：扫描 data/images/questions/{year}/ 目录，返回可用图片路径列表。"""
from __future__ import annotations

import base64
import logging
import mimetypes
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# backend/data/images/questions/
IMAGES_ROOT = Path(__file__).resolve().parents[2] / "data" / "images" / "questions"

# 支持的图片扩展名（按优先级）
_IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def list_question_images(year: int, number: str) -> list[str]:
    """返回某道题的所有图片文件名（不含路径），按自然序排列。

    例如 year=2023, number="05" → ["05.png", "05_2.png"]
    若目录不存在或无匹配文件则返回 []。
    """
    year_dir = IMAGES_ROOT / str(year)
    if not year_dir.is_dir():
        return []

    prefix = number  # e.g. "05"
    results: list[str] = []
    for f in sorted(year_dir.iterdir()):
        if not f.is_file():
            continue
        stem = f.stem  # e.g. "05" or "05_2"
        # 匹配: 精确等于 number，或以 number_ 开头
        if stem == prefix or stem.startswith(f"{prefix}_"):
            if f.suffix.lower() in _IMG_EXTS:
                results.append(f.name)
    return results


def build_image_urls(year: int, number: str, base_url: str = "/api/v1/images") -> list[str]:
    """返回完整 URL 列表，如 ["/api/v1/images/2023/05.png", "/api/v1/images/2023/05_2.png"]"""
    filenames = list_question_images(year, number)
    return [f"{base_url}/{year}/{fn}" for fn in filenames]


def build_image_data_urls(year: int, number: str) -> list[str]:
    """把题目配图读成 base64 data URL，给多模态 LLM 直接看。

    返回 ["data:image/png;base64,xxxx", ...]；目录不存在或无图返回 []。
    LLM 服务端拉不到 localhost:8000 的图，所以不能传相对 URL；上 OSS 又繁琐，
    内嵌 base64 是最简单可靠的方案（一张题图 ~10-30KB base64，token 成本 <100）。
    """
    year_dir = IMAGES_ROOT / str(year)
    if not year_dir.is_dir():
        return []
    filenames = list_question_images(year, number)
    out: list[str] = []
    for fn in filenames:
        fp = year_dir / fn
        try:
            data = fp.read_bytes()
        except OSError:
            logger.exception("读取题图失败 %s", fp)
            continue
        mime, _ = mimetypes.guess_type(fp.name)
        if not mime:
            mime = "image/png"
        b64 = base64.b64encode(data).decode("ascii")
        out.append(f"data:{mime};base64,{b64}")
    return out


def build_image_markdown(year: int, number: str, base_url: str = "/api/v1/images") -> str:
    """为题目生成图片 markdown 片段，嵌入 AI 上下文用。

    多张图时用换行分隔，每张图 alt 取文件名（便于 AI 区分步骤图）。
    """
    filenames = list_question_images(year, number)
    if not filenames:
        return ""
    lines: list[str] = []
    for fn in filenames:
        url = f"{base_url}/{year}/{fn}"
        alt = Path(fn).stem  # e.g. "05" or "05_2"
        lines.append(f"![{alt}]({url})")
    return "\n".join(lines)
