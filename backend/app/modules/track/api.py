from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.track.schemas import MasteryResponse, DashboardResponse, MasteryDetailResponse
from app.modules.track.service import TrackService

router = APIRouter(prefix="/track", tags=["学情追踪"])


@router.get("/mastery", response_model=list[MasteryResponse], summary="知识点掌握度列表")
async def get_mastery(
    subject: Optional[str] = Query(None),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await TrackService(db).get_mastery_list(user_id, subject)


@router.get("/dashboard", response_model=DashboardResponse, summary="学习仪表盘")
async def get_dashboard(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await TrackService(db).get_dashboard(user_id)


@router.get("/mastery-detail", response_model=MasteryDetailResponse, summary="真题掌握情况统计表")
async def get_mastery_detail(
    subject: Optional[str] = Query(None, description="科目: ds/co/os/cn"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await TrackService(db).get_mastery_detail(user_id, subject)
