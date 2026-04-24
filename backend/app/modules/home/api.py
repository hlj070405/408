"""/me/home：聚合首页所需的所有信息。

目标：用户打开 APP 即刻看到
- 个性化开场白（从 profile 解析或默认兜底）
- 最近错题数 + 近 7 天答题统计
- 积分余额
- profile 摘要前 200 字

这是纯聚合 + 读路径；不做任何写操作。
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user_id
from app.modules.memory.service import MemoryService
from app.modules.points.service import PointsService
from app.modules.quiz.models import UserAnswer

router = APIRouter(prefix="/me", tags=["首页"])


# ---------- Schemas ----------

class HomeResponse(BaseModel):
    greeting: str
    profile_summary: str
    recent_wrong_count: int
    total_answered_7d: int
    correct_rate_7d: float | None
    points_balance: int


# ---------- 解析工具 ----------

_GREETING_DEFAULT = "准备好了吗？咱们今天继续推进 408。"

_SECTION_PATTERN = re.compile(
    r"#{1,6}\s*下次开场[^\n]*\n(.+?)(?=\n#{1,6}|\Z)", re.DOTALL
)


def _extract_greeting(profile: str) -> str:
    """从 profile 的「下次开场」板块抓一句话，抓不到就返回默认。"""
    m = _SECTION_PATTERN.search(profile)
    if not m:
        return _GREETING_DEFAULT
    block = m.group(1).strip()
    # 取第一行非空
    for line in block.splitlines():
        line = line.strip().lstrip("-*> ").strip().strip('"“”')
        if line:
            return line[:200]
    return _GREETING_DEFAULT


def _summarize_profile(profile: str, limit: int = 240) -> str:
    # 去掉标题行，保留正文；再截断
    lines = [l for l in profile.splitlines() if l.strip() and not l.strip().startswith("#")]
    text = "\n".join(lines)
    if len(text) <= limit:
        return text
    return text[:limit] + "…"


# ---------- 路由 ----------

@router.get("/home", response_model=HomeResponse, summary="首页聚合数据")
async def get_home(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await MemoryService(db).get_profile(user_id)

    # 近 7 天答题统计
    since = datetime.now(timezone.utc) - timedelta(days=7)
    total_stmt = select(func.count(UserAnswer.id)).where(
        UserAnswer.user_id == user_id, UserAnswer.created_at >= since
    )
    correct_stmt = select(func.count(UserAnswer.id)).where(
        UserAnswer.user_id == user_id,
        UserAnswer.created_at >= since,
        UserAnswer.is_correct.is_(True),
    )
    wrong_all_stmt = select(func.count(UserAnswer.id)).where(
        UserAnswer.user_id == user_id, UserAnswer.is_correct.is_(False)
    )
    total_7d = (await db.execute(total_stmt)).scalar() or 0
    correct_7d = (await db.execute(correct_stmt)).scalar() or 0
    wrong_all = (await db.execute(wrong_all_stmt)).scalar() or 0

    rate = round(correct_7d / total_7d, 3) if total_7d else None

    points = await PointsService(db).get_balance(user_id)

    return HomeResponse(
        greeting=_extract_greeting(profile),
        profile_summary=_summarize_profile(profile),
        recent_wrong_count=wrong_all,
        total_answered_7d=total_7d,
        correct_rate_7d=rate,
        points_balance=points,
    )
