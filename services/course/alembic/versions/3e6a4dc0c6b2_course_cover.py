"""Добавляет имя файла обложки курса.

Revision ID: 3e6a4dc0c6b2
Revises: c6cf4c1e86bc
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '3e6a4dc0c6b2'
down_revision: Union[str, Sequence[str], None] = 'c6cf4c1e86bc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'course',
        sa.Column('cover_filename', sa.Text(), server_default='default.jpg', nullable=False),
    )


def downgrade() -> None:
    op.drop_column('course', 'cover_filename')
