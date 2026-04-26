"""add_comprehensive_question_type

Revision ID: d8e2a4b6f9c1
Revises: c3b1a2f8e5d0
Create Date: 2026-04-26 21:45:00.000000

给 questiontype 枚举类型新增 COMPREHENSIVE 值，用于综合应用题（大题 41-47）。
原 importer 在 QuestionType("comprehensive") 时抛 ValueError 被静默跳过，
导致 17 年 × 7 道 = 119 道大题全部丢失。本 migration 之后重跑 importer 即可补全。

注意：PostgreSQL 的 ALTER TYPE ... ADD VALUE 在某些版本不能在事务中执行，
所以这里关闭 alembic 的事务包装，单独提交。
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "d8e2a4b6f9c1"
down_revision: Union[str, None] = "c3b1a2f8e5d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # IF NOT EXISTS 让此 migration 幂等
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE questiontype ADD VALUE IF NOT EXISTS 'COMPREHENSIVE'")


def downgrade() -> None:
    # PostgreSQL 不支持移除 enum value（至少在 PG14- 不支持），故 downgrade 为空。
    # 若强烈需要回滚，需 DROP TYPE + CREATE TYPE 重建并迁移所有引用列，过于危险。
    pass
