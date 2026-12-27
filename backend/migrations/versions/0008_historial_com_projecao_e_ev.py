"""historial com projecao e ev

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-27 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('prop_picks', sa.Column('hit_pick', sa.Boolean(), server_default=sa.true(), nullable=False))
    op.add_column('prop_picks', sa.Column('projection', sa.Float(), nullable=True))
    op.add_column('prop_picks', sa.Column('p_win', sa.Float(), nullable=True))
    op.add_column('prop_picks', sa.Column('ev', sa.Float(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('prop_picks') as batch:
        batch.drop_column('ev')
        batch.drop_column('p_win')
        batch.drop_column('projection')
        batch.drop_column('hit_pick')
