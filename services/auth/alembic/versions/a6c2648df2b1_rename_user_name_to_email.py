from alembic import op
import sqlalchemy as sa


revision = 'a6c2648df2b1'
down_revision = '0440f41dea4f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('user', 'name', new_column_name='email')
    op.alter_column('user', 'email', existing_type=sa.String(64), type_=sa.String(254))
    op.execute('ALTER INDEX ix_user_name RENAME TO ix_user_email')


def downgrade() -> None:
    op.alter_column('user', 'email', existing_type=sa.String(254), type_=sa.String(64))
    op.alter_column('user', 'email', new_column_name='name')
    op.execute('ALTER INDEX ix_user_email RENAME TO ix_user_name')
