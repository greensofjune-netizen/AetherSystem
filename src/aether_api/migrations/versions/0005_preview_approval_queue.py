"""Add account-scoped preview approval requests and immutable preview snapshots."""

import sqlalchemy as sa
from alembic import op

revision = "0005_preview_approval_queue"
down_revision = "0004_api_domain_constraints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "preview_approval_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("commit_sha", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("reviewed_by_account_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_preview_approval_requests_status",
        ),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_account_id"], ["accounts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_preview_approval_requests_account_id",
        "preview_approval_requests",
        ["account_id"],
    )
    op.create_index(
        "ix_preview_approval_requests_workspace_id",
        "preview_approval_requests",
        ["workspace_id"],
    )
    op.add_column("preview_jobs", sa.Column("approval_request_id", sa.String(length=36), nullable=True))
    op.add_column("preview_jobs", sa.Column("snapshot", sa.JSON(), nullable=True))
    op.add_column("preview_jobs", sa.Column("worker_token_hash", sa.String(length=64), nullable=True))
    with op.batch_alter_table("preview_jobs") as batch_op:
        batch_op.create_foreign_key(
            "fk_preview_jobs_approval_request_id",
            "preview_approval_requests",
            ["approval_request_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index(
        "ix_preview_jobs_approval_request_id",
        "preview_jobs",
        ["approval_request_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_preview_jobs_approval_request_id", table_name="preview_jobs")
    with op.batch_alter_table("preview_jobs") as batch_op:
        batch_op.drop_constraint("fk_preview_jobs_approval_request_id", type_="foreignkey")
    op.drop_column("preview_jobs", "worker_token_hash")
    op.drop_column("preview_jobs", "snapshot")
    op.drop_column("preview_jobs", "approval_request_id")
    op.drop_index("ix_preview_approval_requests_workspace_id", table_name="preview_approval_requests")
    op.drop_index("ix_preview_approval_requests_account_id", table_name="preview_approval_requests")
    op.drop_table("preview_approval_requests")