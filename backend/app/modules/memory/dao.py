from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.memory.models import INITIAL_PROFILE, UserProfile


class MemoryDAO:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(self, user_id: int) -> UserProfile:
        row = (
            await self.db.execute(
                select(UserProfile).where(UserProfile.user_id == user_id)
            )
        ).scalar_one_or_none()
        if row is None:
            row = UserProfile(user_id=user_id, content=INITIAL_PROFILE)
            self.db.add(row)
            await self.db.commit()
            await self.db.refresh(row)
        return row

    async def update_content(self, user_id: int, content: str) -> UserProfile:
        row = await self.get_or_create(user_id)
        row.content = content
        await self.db.commit()
        await self.db.refresh(row)
        return row
