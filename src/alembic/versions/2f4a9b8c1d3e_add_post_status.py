"""add post status

Revision ID: 2f4a9b8c1d3e
Revises: 7eec5dd12d69
Create Date: 2026-12-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2f4a9b8c1d3e'
down_revision: Union[str, Sequence[str], None] = '7eec5dd12d69'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'posts',
        sa.Column(
            'status',
            sa.Enum(
                'active',
                'not_found',
                'error',
                name='post_status',
                native_enum=False,
            ),
            nullable=False,
            server_default='active',
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('posts') as batch_op:
        batch_op.drop_column('status')
