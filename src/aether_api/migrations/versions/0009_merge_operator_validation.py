"""Merge workspace operator and validation queue migration heads."""

revision = "0009_merge_operator_validation"
down_revision = (
    "0008_validation_run_queue",
    "0008_workspace_operator_ledger",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
