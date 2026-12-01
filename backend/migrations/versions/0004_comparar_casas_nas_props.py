"""comparar casas nas props

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-01 07:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('player_props', sa.Column('over_book', sa.String(), nullable=True))
    op.add_column('player_props', sa.Column('under_book', sa.String(), nullable=True))
    op.add_column('player_props', sa.Column('offers', sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('player_props', 'offers')
    op.drop_column('player_props', 'under_book')
    op.drop_column('player_props', 'over_book')
