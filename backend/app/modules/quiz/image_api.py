"""题目图片 API：从 data/images/questions/{year}/{filename} 提供静态图片。"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.images import IMAGES_ROOT

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/images", tags=["题目图片"])


@router.get("/{year}/{filename}", summary="获取题目图片")
async def get_question_image(year: int, filename: str):
    """返回 data/images/questions/{year}/{filename} 的图片文件。

    前端 Markdown 里用 ![alt](/api/v1/images/2023/05.png) 引用。
    """
    # 防路径穿越：只允许 数字年份/文件名 格式
    safe_name = Path(filename).name  # 去掉可能的 ../ 前缀
    if not safe_name or safe_name != filename:
        raise HTTPException(status_code=400, detail="非法文件名")

    filepath = IMAGES_ROOT / str(year) / safe_name
    if not filepath.is_file():
        raise HTTPException(status_code=404, detail="图片不存在")

    # 根据 extension 推断 media type
    ext = filepath.suffix.lower()
    media_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    media_type = media_map.get(ext, "application/octet-stream")

    return FileResponse(filepath, media_type=media_type)
