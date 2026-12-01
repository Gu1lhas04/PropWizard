"""historial das recomendacoes

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-01 17:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'prop_picks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('game_id', sa.String(), nullable=False),
        sa.Column('game_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('player_name', sa.String(), nullable=False),
        sa.Column('team_name', sa.String(), nullable=True),
        sa.Column('opponent', sa.String(), nullable=True),
        sa.Column('market_key', sa.String(), nullable=False),
        sa.Column('stat_label', sa.String(), nullable=False),
        sa.Column('line', sa.Float(), nullable=False),
        sa.Column('side', sa.String(), nullable=False),
        sa.Column('hit_rate', sa.Float(), nullable=False),
        sa.Column('odds', sa.Float(), nullable=True),
        sa.Column('book', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('result', sa.String(), nullable=True),
        sa.Column('actual', sa.Float(), nullable=True),
        sa.Column('graded_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('game_id', 'player_id', 'market_key', name='uq_prop_picks_game_player_market'),
    )
    op.create_index(op.f('ix_prop_picks_game_id'), 'prop_picks', ['game_id'], unique=False)
    op.create_index(op.f('ix_prop_picks_game_time'), 'prop_picks', ['game_time'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_prop_picks_game_time'), table_name='prop_picks')
    op.drop_index(op.f('ix_prop_picks_game_id'), table_name='prop_picks')
    op.drop_table('prop_picks')
