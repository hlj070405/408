from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notebook.models import UserNotebook, NotebookChunk


class NotebookDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_notebook(self, notebook: UserNotebook) -> UserNotebook:
        self.db.add(notebook)
        await self.db.commit()
        await self.db.refresh(notebook)
        return notebook

    async def list_by_user(self, user_id: int) -> Sequence[UserNotebook]:
        stmt = (
            select(UserNotebook)
            .where(UserNotebook.user_id == user_id)
            .order_by(UserNotebook.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def insert_chunk(self, chunk: NotebookChunk) -> NotebookChunk:
        self.db.add(chunk)
        await self.db.commit()
        await self.db.refresh(chunk)
        return chunk
