"""Index pending submissions by creation time."""

import sqlalchemy as sa
from alembic import op


revision = '8d142c21b6bc'
down_revision = '0fa3f6b6d995'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        'ix_submission_running_created',
        'submission',
        ['created_at'],
        postgresql_where=sa.text("status = 'RUNNING'"),
    )


def downgrade() -> None:
    op.drop_index('ix_submission_running_created', table_name='submission')
