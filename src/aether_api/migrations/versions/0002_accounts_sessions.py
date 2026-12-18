"""Add durable accounts, sessions, and workspace ownership."""

import sqlalchemy as sa
from alembic import op

revision = "0002_accounts_sessions"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=256), nullable=False),
        sa.Column("role", sa.String(length=80), nullable=False, server_default="Workspace member"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("email", name="uq_accounts_email"),
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.String(length=64), primary_key=True),
        sa.Column("account_id", sa.String(length=36), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_sessions_account_id", "sessions", ["account_id"])
    with op.batch_alter_table("workspaces") as batch_op:
        batch_op.add_column(sa.Column("account_id", sa.String(length=36), nullable=True))
        batch_op.create_foreign_key(
            "fk_workspaces_account_id_accounts",
            "accounts",
            ["account_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index("ix_workspaces_account_id", ["account_id"])
    with op.batch_alter_table("settings") as batch_op:
        batch_op.add_column(sa.Column("account_id", sa.String(length=36), nullable=True))
        batch_op.create_foreign_key(
            "fk_settings_account_id_accounts",
            "accounts",
            ["account_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index("uq_settings_account_id", ["account_id"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("settings") as batch_op:
        batch_op.drop_index("uq_settings_account_id")
        batch_op.drop_constraint("fk_settings_account_id_accounts", type_="foreignkey")
        batch_op.drop_column("account_id")
    with op.batch_alter_table("workspaces") as batch_op:
        batch_op.drop_index("ix_workspaces_account_id")
        batch_op.drop_constraint("fk_workspaces_account_id_accounts", type_="foreignkey")
        batch_op.drop_column("account_id")
    op.drop_index("ix_sessions_account_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("accounts")