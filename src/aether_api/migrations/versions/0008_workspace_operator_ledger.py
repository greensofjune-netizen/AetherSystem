"""Add the workspace operator ledger."""

import sqlalchemy as sa
from alembic import op

revision = "0008_workspace_operator_ledger"
down_revision = "0007_preview_preflight_result"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspace_operator_ledger",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=True),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind IN ('task', 'event', 'behavior', 'synchronicity')", name="ck_workspace_operator_ledger_kind"),
        sa.CheckConstraint("status IN ('open', 'in_progress', 'resolved', 'observed')", name="ck_workspace_operator_ledger_status"),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workspace_operator_ledger_account_id", "workspace_operator_ledger", ["account_id"])
    op.create_index("ix_workspace_operator_ledger_workspace_id", "workspace_operator_ledger", ["workspace_id"])
    op.create_index("ix_workspace_operator_ledger_kind", "workspace_operator_ledger", ["kind"])


def downgrade() -> None:
    op.drop_index("ix_workspace_operator_ledger_kind", table_name="workspace_operator_ledger")
    op.drop_index("ix_workspace_operator_ledger_workspace_id", table_name="workspace_operator_ledger")
    op.drop_index("ix_workspace_operator_ledger_account_id", table_name="workspace_operator_ledger")
    op.drop_table("workspace_operator_ledger")
