from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.notebook.schemas import NotebookListItem, NotebookUploadResponse
from app.modules.notebook.service import (
    ExtractionEmptyError,
    NotebookService,
    UnsupportedNoteType,
)

router = APIRouter(prefix="/notebook", tags=["个人笔记空间"])


@router.post(
    "/upload",
    response_model=NotebookUploadResponse,
    summary="上传笔记（支持 .md / .txt / 可抽字 PDF，自动切块+向量化，进 RAG 私有索引）",
)
async def upload_notebook(
    file: UploadFile = File(..., description="笔记文件"),
    title: str = Form("", description="可选自定义标题；为空则用文件名"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="上传文件为空")
    try:
        return await NotebookService(db).upload_file(
            user_id=user_id,
            title=title,
            filename=file.filename or "untitled",
            content_type=file.content_type,
            data=data,
        )
    except UnsupportedNoteType as e:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(e))
    except ExtractionEmptyError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.get("/list", response_model=list[NotebookListItem], summary="我的笔记列表")
async def list_notebooks(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await NotebookService(db).list_notebooks(user_id)


@router.delete("/{notebook_id}", summary="删除笔记（连带 RAG 向量）")
async def delete_notebook(
    notebook_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    ok = await NotebookService(db).delete_notebook(user_id, notebook_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="笔记不存在或无权限")
    return {"deleted": notebook_id}
