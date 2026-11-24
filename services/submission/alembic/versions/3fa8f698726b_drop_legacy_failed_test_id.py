"""Remove the obsolete failed test ID column."""

import sqlalchemy as sa
from alembic import op


revision = '3fa8f698726b'
down_revision = 'ccf52135b3a1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column('submission', 'legacy_failed_test_id')


def downgrade() -> None:
    op.add_column('submission', sa.Column('legacy_failed_test_id', sa.Integer(), nullable=True))
