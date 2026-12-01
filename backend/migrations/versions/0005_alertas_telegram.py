"""alertas telegram

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-01 07:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('users') as batch:
        batch.add_column(sa.Column('telegram_chat_id', sa.BigInteger(), nullable=True))
        batch.add_column(sa.Column('telegram_alerts', sa.JSON(), nullable=True))
        batch.create_unique_constraint('uq_users_telegram_chat_id', ['telegram_chat_id'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('users') as batch:
        batch.drop_constraint('uq_users_telegram_chat_id', type_='unique')
        batch.drop_column('telegram_alerts')
        batch.drop_column('telegram_chat_id')
