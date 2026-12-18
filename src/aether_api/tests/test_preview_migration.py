import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, patch

migration_path = (
    Path(__file__).resolve().parents[1]
    / "migrations"
    / "versions"
    / "0007_preview_preflight_result.py"
)
spec = importlib.util.spec_from_file_location("preview_migration_0007", migration_path)
if spec is None or spec.loader is None:
    raise ImportError("Preview migration module could not be loaded.")
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def test_downgrade_preserves_completed_jobs_as_failed_before_constraint_restore():
    batch_op = MagicMock()
    with (
        patch.object(migration.op, "execute") as execute,
        patch.object(migration.op, "drop_column") as drop_column,
        patch.object(migration.op, "batch_alter_table") as batch_alter_table,
    ):
        batch_alter_table.return_value.__enter__.return_value = batch_op

        migration.downgrade()

    update_statement = str(execute.call_args.args[0])
    assert "SET status = 'failed'" in update_statement
    assert "WHERE status = 'completed'" in update_statement
    drop_column.assert_called_once_with("preview_jobs", "result_summary")
    batch_op.drop_constraint.assert_called_once_with(
        "ck_preview_jobs_status", type_="check"
    )
    batch_op.create_check_constraint.assert_called_once_with(
        "ck_preview_jobs_status",
        "status IN ('queued', 'running', 'expired', 'failed')",
    )
