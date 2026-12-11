"""add sync status and error column

Revision ID: f290f162ff4e
Revises: 69efe053f7f5
Create Date: 2026-12-09 18:04:29.086650

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f290f162ff4e'
down_revision: str | Sequence[str] | None = '69efe053f7f5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Use a temporary server default so this also works when sync_state
    # already contains rows from an earlier migration.
    op.add_column(
        "sync_state",
        sa.Column(
            "sync_status",
            sa.String(length=30),
            nullable=False,
            server_default="pending",
        ),
    )
    op.alter_column("sync_state", "sync_status", server_default=None)
    op.add_column(
        "sync_state",
        sa.Column("last_error", sa.String(length=2000), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("sync_state", "last_error")
    op.drop_column("sync_state", "sync_status")
