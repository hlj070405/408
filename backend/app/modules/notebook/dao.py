from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notebook.models import UserNotebook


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

    async def get_notebook(self, user_id: int, notebook_id: int) -> Optional[UserNotebook]:
        stmt = select(UserNotebook).where(
            UserNotebook.id == notebook_id, UserNotebook.user_id == user_id
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def update(self, notebook: UserNotebook) -> UserNotebook:
        await self.db.commit()
        await self.db.refresh(notebook)
        return notebook

    async def delete(self, notebook: UserNotebook) -> None:
        await self.db.delete(notebook)
        await self.db.commit()
