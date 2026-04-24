from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.points.models import PointsLedger, UserPoints


class PointsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_or_create(self, user_id: int) -> UserPoints:
        row = (
            await self.db.execute(
                select(UserPoints).where(UserPoints.user_id == user_id)
            )
        ).scalar_one_or_none()
        if row is None:
            row = UserPoints(user_id=user_id, balance=0)
            self.db.add(row)
            await self.db.flush()
        return row

    async def award(self, user_id: int, delta: int, reason: str) -> int:
        """记一笔积分（可正可负），返回新余额。"""
        acc = await self._get_or_create(user_id)
        acc.balance = max(0, acc.balance + delta)
        self.db.add(PointsLedger(user_id=user_id, delta=delta, reason=reason))
        await self.db.commit()
        await self.db.refresh(acc)
        return acc.balance

    async def get_balance(self, user_id: int) -> int:
        """读路径：若账户不存在则懒创建，但不 commit（交由请求边界统一提交）。"""
        acc = await self._get_or_create(user_id)
        return acc.balance
