"""笔记文本抽取纯函数测试。

覆盖：
- 扩展名 / content-type 的类型推断
- md / txt 的 UTF-8 + GBK 容错解码
- 不支持类型的 UnsupportedNoteType 抛出
- （PDF 抽取需要真实 PDF 才能完整测；只冒烟测空 PDF 抛 ExtractionEmptyError 的行为）
"""
import io

import pytest
from pypdf import PdfWriter

from app.modules.notebook.extractor import (
    ExtractionEmptyError,
    UnsupportedNoteType,
    extract_from_bytes,
    extract_markdown_or_text,
    infer_file_type,
)


# ---------- infer_file_type ----------

@pytest.mark.parametrize("filename,expected", [
    ("note.md", "markdown"),
    ("README.markdown", "markdown"),
    ("notes.txt", "text"),
    ("paper.pdf", "pdf"),
    ("scan.PNG", "image"),
    ("photo.jpg", "image"),
    ("photo.JPEG", "image"),
])
def test_infer_by_extension(filename, expected):
    assert infer_file_type(filename) == expected


def test_infer_by_content_type_fallback():
    assert infer_file_type("weirdname", "application/pdf") == "pdf"
    assert infer_file_type("nothing", "text/markdown") == "markdown"
    assert infer_file_type("nothing", "image/png") == "image"


def test_infer_raises_for_unknown():
    with pytest.raises(UnsupportedNoteType):
        infer_file_type("weird.xyz", "application/octet-stream")


# ---------- extract_markdown_or_text ----------

def test_extract_md_utf8():
    text = "# 标题\n这是一段笔记"
    assert extract_markdown_or_text(text.encode("utf-8")) == text


def test_extract_md_utf8_bom():
    text = "# 标题"
    assert extract_markdown_or_text(("\ufeff" + text).encode("utf-8")) == text


def test_extract_md_gbk_fallback():
    text = "进程和线程"
    data = text.encode("gbk")
    # 不是合法 utf-8 时应回退到 gbk
    assert extract_markdown_or_text(data) == text


# ---------- extract_from_bytes dispatch ----------

def test_dispatch_markdown():
    content = "## 操作系统\n进程同步..."
    ft, text = extract_from_bytes(content.encode("utf-8"), "os_note.md", "text/markdown")
    assert ft == "markdown"
    assert "进程同步" in text


def test_dispatch_text():
    content = "纯文本笔记"
    ft, text = extract_from_bytes(content.encode("utf-8"), "a.txt", "text/plain")
    assert ft == "text"
    assert text == content


def test_dispatch_unsupported_image():
    with pytest.raises(UnsupportedNoteType, match="OCR"):
        extract_from_bytes(b"\x89PNG\r\n", "scan.png", "image/png")


def test_dispatch_empty_pdf_raises():
    """无文本内容的空 PDF 应报 ExtractionEmptyError（模拟扫描件场景）。"""
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    buf = io.BytesIO()
    writer.write(buf)
    buf.seek(0)
    with pytest.raises(ExtractionEmptyError):
        extract_from_bytes(buf.read(), "scan.pdf", "application/pdf")
