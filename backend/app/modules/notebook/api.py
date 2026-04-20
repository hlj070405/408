from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.notebook.schemas import NotebookUploadResponse, NotebookListItem
from app.modules.notebook.service import NotebookService

router = APIRouter(prefix="/notebook", tags=["个人笔记空间"])


@router.post("/upload", response_model=NotebookUploadResponse, summary="上传笔记")
async def upload_notebook(
    title: str = Form(...),
    file_type: str = Form(...),
    raw_text: str = Form(""),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await NotebookService(db).upload(user_id, title, file_type, raw_text)


@router.get("/list", response_model=list[NotebookListItem], summary="笔记列表")
async def list_notebooks(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await NotebookService(db).list_notebooks(user_id)
