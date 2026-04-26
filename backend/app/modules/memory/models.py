"""用户档案（Profile）— AI 自维护的自然语言用户模型。

核心理念：
- 每个用户一份 <1000 字的自由格式档案（Markdown）
- 主 Agent 启动时读入 system prompt，不再中途修改
- 后台「记忆模式」分身通过 update_profile 工具改写
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
# 强制注册 User 元数据，避免后台 worker 在独立 session 中 flush 时
# 报 NoReferencedTableError: could not find table 'users'
from app.modules.auth.models import User  # noqa: F401


INITIAL_PROFILE = (
    "# 用户档案（AI 维护，请保持在 1000 字以内）\n\n"
    "尚无记录。这是第一次对话，你将在接下来的交流中观察用户，"
    "并在合适的时机通过记忆模式更新本档案。\n\n"
    "建议的板块：目标 / 薄弱 / 已掌握 / 最近状态 / 偏好 / 下次开场白。\n"
)


class UserProfile(Base):
    """用户自然语言档案。主键即 user_id，每人一行。"""

    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), primary_key=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, default=INITIAL_PROFILE)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
