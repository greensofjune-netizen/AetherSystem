"""Record completed static preview preflight results."""

import sqlalchemy as sa
from alembic import op

revision = "0007_preview_preflight_result"
down_revision = "0006_preview_snapshot_hash"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("preview_jobs") as batch_op:
        batch_op.drop_constraint("ck_preview_jobs_status", type_="check")
        batch_op.create_check_constraint(
            "ck_preview_jobs_status",
            "status IN ('queued', 'running', 'completed', 'expired', 'failed')",
        )
    op.add_column(
        "preview_jobs",
        sa.Column("result_summary", sa.String(length=1000), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("preview_jobs", "result_summary")
    with op.batch_alter_table("preview_jobs") as batch_op:
        batch_op.drop_constraint("ck_preview_jobs_status", type_="check")
        batch_op.create_check_constraint(
            "ck_preview_jobs_status",
            "status IN ('queued', 'running', 'expired', 'failed')",
        )
