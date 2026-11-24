"""Store the details of the first wrong answer."""

import sqlalchemy as sa
from alembic import op


revision = '7e6eaf6e2e8b'
down_revision = '3fa8f698726b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('submission', sa.Column('wrong_answer_details', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('submission', 'wrong_answer_details')
