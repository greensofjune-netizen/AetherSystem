"""Add queue callback state to validation runs."""

import sqlalchemy as sa
from alembic import op

revision = "0008_validation_run_queue"
down_revision = "0007_preview_preflight_result"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "validation_runs",
        sa.Column("worker_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "validation_runs",
        sa.Column("result_summary", sa.String(length=1000), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("validation_runs", "result_summary")
    op.drop_column("validation_runs", "worker_token_hash")