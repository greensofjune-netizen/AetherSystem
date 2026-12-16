"""Bind preview approval decisions to an immutable workspace snapshot."""

import sqlalchemy as sa
from alembic import op

revision = "0006_preview_snapshot_hash"
down_revision = "0005_preview_approval_queue"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "preview_approval_requests",
        sa.Column("snapshot_hash", sa.String(length=64), server_default="", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("preview_approval_requests", "snapshot_hash")