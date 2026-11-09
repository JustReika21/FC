"""Add ordered lesson test cases.

Revision ID: 4a2b9c7d1e03
Revises: 9ed690783221
Create Date: 2026-12-18
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '4a2b9c7d1e03'
down_revision: Union[str, Sequence[str], None] = '9ed690783221'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'lesson_test_case',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('lesson_content_id', sa.Integer(), nullable=False),
        sa.Column('position', sa.SmallInteger(), nullable=False),
        sa.Column('input', sa.String(), nullable=False),
        sa.Column('output', sa.String(), nullable=False),
        sa.Column('visible', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ['lesson_content_id'],
            ['lesson_content.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'lesson_content_id',
            'position',
            name='lesson_content_test_case_position_uq',
        ),
        sa.CheckConstraint('position > 0', name='lesson_test_case_position_positive'),
    )
    op.create_index(
        'ix_lesson_test_case_lesson_content_id',
        'lesson_test_case',
        ['lesson_content_id'],
        unique=False,
    )
    op.alter_column('lesson_test_case', 'visible', server_default=None)


def downgrade() -> None:
    op.drop_index(
        'ix_lesson_test_case_lesson_content_id',
        table_name='lesson_test_case',
    )
    op.drop_table('lesson_test_case')
