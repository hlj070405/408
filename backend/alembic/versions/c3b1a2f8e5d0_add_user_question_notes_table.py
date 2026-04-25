"""add_user_question_notes_table

Revision ID: c3b1a2f8e5d0
Revises: af4d940e50ce
Create Date: 2026-04-25 15:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3b1a2f8e5d0'
down_revision: Union[str, None] = 'af4d940e50ce'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_question_notes',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('question_id', sa.Integer(), nullable=False),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['question_id'], ['questions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_uqn_user_qid_time', 'user_question_notes', ['user_id', 'question_id', 'created_at'])
    op.create_index(op.f('ix_user_question_notes_user_id'), 'user_question_notes', ['user_id'])
    op.create_index(op.f('ix_user_question_notes_question_id'), 'user_question_notes', ['question_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_user_question_notes_question_id'), table_name='user_question_notes')
    op.drop_index(op.f('ix_user_question_notes_user_id'), table_name='user_question_notes')
    op.drop_index('ix_uqn_user_qid_time', table_name='user_question_notes')
    op.drop_table('user_question_notes')
