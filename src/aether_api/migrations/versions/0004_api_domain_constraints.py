"""Constrain API enum and numeric domain columns."""

from alembic import op

revision = "0004_api_domain_constraints"
down_revision = "0003_settings_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("workspaces") as batch_op:
        batch_op.create_check_constraint(
            "ck_workspaces_runtime",
            "runtime IN ('TypeScript 24', 'Python 3.15')",
        )
    with op.batch_alter_table("workspace_files") as batch_op:
        batch_op.create_check_constraint("ck_workspace_files_revision", "revision >= 1")
    with op.batch_alter_table("deployment_approvals") as batch_op:
        batch_op.create_check_constraint(
            "ck_deployment_approvals_environment",
            "environment IN ('development', 'staging', 'production')",
        )
    with op.batch_alter_table("settings") as batch_op:
        batch_op.create_check_constraint("ck_settings_workspace_limit", "workspace_limit BETWEEN 1 AND 100")
        batch_op.create_check_constraint(
            "ck_settings_monthly_compute_percent",
            "monthly_compute_percent BETWEEN 0 AND 100",
        )


def downgrade() -> None:
    with op.batch_alter_table("settings") as batch_op:
        batch_op.drop_constraint("ck_settings_monthly_compute_percent", type_="check")
        batch_op.drop_constraint("ck_settings_workspace_limit", type_="check")
    with op.batch_alter_table("deployment_approvals") as batch_op:
        batch_op.drop_constraint("ck_deployment_approvals_environment", type_="check")
    with op.batch_alter_table("workspace_files") as batch_op:
        batch_op.drop_constraint("ck_workspace_files_revision", type_="check")
    with op.batch_alter_table("workspaces") as batch_op:
        batch_op.drop_constraint("ck_workspaces_runtime", type_="check")