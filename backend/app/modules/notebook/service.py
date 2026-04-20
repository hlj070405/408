from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notebook.dao import NotebookDAO
from app.modules.notebook.models import UserNotebook
from app.modules.notebook.schemas import NotebookUploadResponse, NotebookListItem


class NotebookService:
    def __init__(self, db: AsyncSession):
        self.dao = NotebookDAO(db)

    async def upload(self, user_id: int, title: str, file_type: str, raw_text: str) -> NotebookUploadResponse:
        notebook = UserNotebook(
            user_id=user_id,
            title=title,
            file_type=file_type,
            raw_text=raw_text,
        )
        notebook = await self.dao.create_notebook(notebook)
        # TODO: 分片 + embedding 入库
        return NotebookUploadResponse.model_validate(notebook)

    async def list_notebooks(self, user_id: int) -> list[NotebookListItem]:
        rows = await self.dao.list_by_user(user_id)
        return [NotebookListItem.model_validate(r) for r in rows]
