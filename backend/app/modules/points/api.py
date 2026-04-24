"""积分 API：余额 + 流水。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.points.models import PointsLedger
from app.modules.points.service import PointsService

router = APIRouter(prefix="/points", tags=["积分"])


class LedgerItem(BaseModel):
    id: int
    delta: int
    reason: str
    created_at: str


class PointsMeResponse(BaseModel):
    balance: int
    recent_ledger: list[LedgerItem]


@router.get("/me", response_model=PointsMeResponse, summary="我的积分 + 近 20 条流水")
async def get_my_points(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    balance = await PointsService(db).get_balance(user_id)
    rows = (
        await db.execute(
            select(PointsLedger)
            .where(PointsLedger.user_id == user_id)
            .order_by(PointsLedger.created_at.desc())
            .limit(20)
        )
    ).scalars().all()
    return PointsMeResponse(
        balance=balance,
        recent_ledger=[
            LedgerItem(
                id=r.id,
                delta=r.delta,
                reason=r.reason,
                created_at=r.created_at.isoformat(),
            )
            for r in rows
        ],
    )
