"""add campaign analytics enabled

Revision ID: 9c1e7a4b2d6f
Revises: 2f4a9b8c1d3e
Create Date: 2026-12-31 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9c1e7a4b2d6f'
down_revision: Union[str, Sequence[str], None] = '2f4a9b8c1d3e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'campaigns',
        sa.Column(
            'analytics_enabled',
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('campaigns') as batch_op:
        batch_op.drop_column('analytics_enabled')
