"""用户笔记的文本抽取。纯函数，方便测试。

- Markdown / Text：按 UTF-8 直接解码
- PDF：用 pypdf 抽文字（注意：扫描件/图片 PDF 抽不出东西，返回空串）
- 图片 / 扫描件：首期不支持，抛 UnsupportedNoteType

后续若要支持扫描件，在 extract_from_bytes 里加 MinerU 调用分支。
"""
from __future__ import annotations

import io
from typing import Literal

from pypdf import PdfReader


NoteFileType = Literal["markdown", "text", "pdf", "image"]


class UnsupportedNoteType(ValueError):
    pass


class ExtractionEmptyError(ValueError):
    """能识别格式但抽不到任何文本（如扫描件 PDF）"""


def infer_file_type(filename: str, content_type: str | None = None) -> NoteFileType:
    """从文件名 + HTTP content_type 推断类型。优先用扩展名。"""
    name = (filename or "").lower()
    if name.endswith((".md", ".markdown")):
        return "markdown"
    if name.endswith((".txt",)):
        return "text"
    if name.endswith(".pdf"):
        return "pdf"
    if name.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")):
        return "image"
    # fallback to content_type
    ct = (content_type or "").lower()
    if "markdown" in ct:
        return "markdown"
    if "pdf" in ct:
        return "pdf"
    if ct.startswith("image/"):
        return "image"
    if ct.startswith("text/"):
        return "text"
    raise UnsupportedNoteType(f"无法识别的笔记文件类型: {filename} ({content_type})")


def extract_markdown_or_text(data: bytes) -> str:
    """md / txt 直接 UTF-8 解码（容错 GBK）。"""
    # utf-8-sig 优先：能吃掉 BOM；纯 utf-8 作为兼容后备
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_pdf(data: bytes) -> str:
    """用 pypdf 抽 PDF 文本。扫描件抽不出就返回空串，交由调用方判断。"""
    reader = PdfReader(io.BytesIO(data))
    pages_text: list[str] = []
    for page in reader.pages:
        t = page.extract_text() or ""
        pages_text.append(t)
    return "\n\n".join(pages_text).strip()


def extract_from_bytes(
    data: bytes, filename: str, content_type: str | None = None
) -> tuple[NoteFileType, str]:
    """根据类型抽取文本。返回 (file_type, text)。
    抛 UnsupportedNoteType / ExtractionEmptyError。
    """
    file_type = infer_file_type(filename, content_type)
    if file_type in ("markdown", "text"):
        text = extract_markdown_or_text(data)
    elif file_type == "pdf":
        text = extract_pdf(data)
        if not text.strip():
            raise ExtractionEmptyError(
                "PDF 抽不到文字内容（可能是扫描件/图片版）。暂不支持扫描件，请上传可复制文字的 PDF 或先转为 Markdown。"
            )
    else:  # image
        raise UnsupportedNoteType(
            "图片/扫描件暂未接入 OCR 通道，下一期上线。请先上传 Markdown 或可复制文字的 PDF。"
        )
    return file_type, text
