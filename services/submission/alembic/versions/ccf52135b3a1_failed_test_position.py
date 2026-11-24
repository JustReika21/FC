"""Store failed test positions and preserve historical IDs."""

import sqlalchemy as sa
from alembic import op


revision = 'ccf52135b3a1'
down_revision = 'c730fe237367'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('submission', 'failed_test_id', new_column_name='legacy_failed_test_id')
    op.add_column('submission', sa.Column('failed_test_position', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.execute("""
        LOCK TABLE submission IN ACCESS EXCLUSIVE MODE
    """)
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM submission WHERE failed_test_position IS NOT NULL) THEN
                RAISE EXCEPTION 'Cannot migrate populated failed_test_position values to IDs';
            END IF;
        END $$
    """)
    op.drop_column('submission', 'failed_test_position')
    op.alter_column('submission', 'legacy_failed_test_id', new_column_name='failed_test_id')
