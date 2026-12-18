"""Create the initial Aether API schema."""

import sqlalchemy as sa
from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("repository", sa.String(length=512), nullable=False),
        sa.Column("branch", sa.String(length=255), nullable=False, server_default="main"),
        sa.Column("runtime", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="running"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('running', 'suspended', 'deleting')", name="ck_workspaces_status"),
    )
    op.create_table(
        "workspace_files",
        sa.Column("workspace_id", sa.String(length=36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("path", sa.String(length=1024), primary_key=True),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "validation_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("workspace_id", sa.String(length=36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("commit_sha", sa.String(length=128), nullable=False, server_default="working-tree"),
        sa.Column("checks", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="queued"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('queued', 'running', 'completed', 'failed')", name="ck_validation_runs_status"),
    )
    op.create_index("ix_validation_runs_workspace_id", "validation_runs", ["workspace_id"])
    op.create_table(
        "branch_pushes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("workspace_id", sa.String(length=36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("branch", sa.String(length=255), nullable=False),
        sa.Column("commit_sha", sa.String(length=128), nullable=False),
        sa.Column("protected_branch", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="queued"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('queued', 'completed', 'rejected')", name="ck_branch_pushes_status"),
    )
    op.create_index("ix_branch_pushes_workspace_id", "branch_pushes", ["workspace_id"])
    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("workspace_id", sa.String(length=36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("language_mode", sa.String(length=64), nullable=False),
        sa.Column("response", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("language_mode IN ('English', 'Latin', 'Egyptian transliteration')", name="ck_chat_messages_language_mode"),
    )
    op.create_index("ix_chat_messages_workspace_id", "chat_messages", ["workspace_id"])
    op.create_table(
        "preview_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("workspace_id", sa.String(length=36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("commit_sha", sa.String(length=128), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="queued"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('queued', 'running', 'expired', 'failed')", name="ck_preview_jobs_status"),
    )
    op.create_index("ix_preview_jobs_workspace_id", "preview_jobs", ["workspace_id"])
    op.create_table(
        "deployment_approvals",
        sa.Column("deployment_id", sa.String(length=128), primary_key=True),
        sa.Column("environment", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="approved"),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('approved', 'rejected')", name="ck_deployment_approvals_status"),
    )
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("git_status", sa.String(length=64), nullable=False),
        sa.Column("organization", sa.String(length=255), nullable=False),
        sa.Column("review_policy", sa.String(length=255), nullable=False),
        sa.Column("retention", sa.String(length=64), nullable=False),
        sa.Column("workspace_limit", sa.Integer(), nullable=False),
        sa.Column("monthly_compute_percent", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("settings")
    op.drop_table("deployment_approvals")
    op.drop_index("ix_preview_jobs_workspace_id", table_name="preview_jobs")
    op.drop_table("preview_jobs")
    op.drop_index("ix_chat_messages_workspace_id", table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_index("ix_branch_pushes_workspace_id", table_name="branch_pushes")
    op.drop_table("branch_pushes")
    op.drop_index("ix_validation_runs_workspace_id", table_name="validation_runs")
    op.drop_table("validation_runs")
    op.drop_table("workspace_files")
    op.drop_table("workspaces")