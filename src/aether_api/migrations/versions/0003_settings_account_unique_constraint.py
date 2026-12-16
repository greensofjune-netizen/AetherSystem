"""Align settings uniqueness with ORM metadata."""

from alembic import op

revision = "0003_settings_unique"
down_revision = "0002_accounts_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("settings") as batch_op:
        batch_op.drop_index("uq_settings_account_id")
        batch_op.create_unique_constraint("uq_settings_account_id", ["account_id"])


def downgrade() -> None:
    with op.batch_alter_table("settings") as batch_op:
        batch_op.drop_constraint("uq_settings_account_id", type_="unique")
        batch_op.create_index("uq_settings_account_id", ["account_id"], unique=True)