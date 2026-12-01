import json
from pathlib import Path
from unittest.mock import Mock

import pytest

pytest.importorskip("cryptography.fernet")

from aether_engine.archimedes_recovery import (
    _write_new,
    create_recovery_snapshot,
    node_health,
    run_job,
    submit_job,
    verify_and_restore,
)


def sample_project(path: Path) -> None:
    path.mkdir()
    (path / "pyproject.toml").write_text("[project]\nname='sample'\n")
    (path / "src").mkdir()
    (path / "src/app.py").write_text("print('verified')\n")
    (path / ".env").write_text("must-not-back-up")
    (path / "build").mkdir()
    (path / "build/generated.bin").write_bytes(b"excluded")
    (path / "family").mkdir()
    (path / "family/private.txt").write_text("do-not-export")
    (path / "vault-recovery.json").write_text("do-not-export")


def test_snapshot_restore_round_trip_verifies_hashes(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    snapshot = tmp_path / "archimedes.recovery.json"
    key = tmp_path / "archimedes.recovery.key"

    report = create_recovery_snapshot(project, snapshot, key)
    restored = tmp_path / "restored"
    proof = verify_and_restore(snapshot, key, restored)

    assert report["file_count"] >= 2
    assert proof["verified_files"] == report["file_count"]
    assert proof["manifest_integrity"] == "VERIFIED"
    assert (restored / "src/app.py").read_text() == "print('verified')\n"
    assert not (restored / ".env").exists()
    assert not (restored / "build/generated.bin").exists()
    assert not (restored / "family/private.txt").exists()
    assert not (restored / "vault-recovery.json").exists()
    assert ".env" not in snapshot.read_text()
    assert snapshot.stat().st_mode & 0o077 == 0
    assert key.stat().st_mode & 0o077 == 0


def test_restore_rejects_tampering_and_preserves_destination(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    snapshot = tmp_path / "snapshot"
    key = tmp_path / "key"
    create_recovery_snapshot(project, snapshot, key)
    envelope = json.loads(snapshot.read_text())
    envelope["payload"] = envelope["payload"][:-2] + "AA"
    snapshot.write_text(json.dumps(envelope))

    with pytest.raises(ValueError, match="integrity check failed"):
        verify_and_restore(snapshot, key, tmp_path / "restore")

    assert not (tmp_path / "restore").exists()


def test_restore_rejects_nonempty_destination(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    snapshot = tmp_path / "snapshot"
    key = tmp_path / "key"
    create_recovery_snapshot(project, snapshot, key)
    destination = tmp_path / "restore"
    destination.mkdir()
    marker = destination / "keep"
    marker.write_text("original")

    with pytest.raises(ValueError, match="non-empty"):
        verify_and_restore(snapshot, key, destination)

    assert marker.read_text() == "original"


def test_restore_rolls_back_when_manifest_hash_does_not_match(tmp_path, monkeypatch):
    project = tmp_path / "project"
    sample_project(project)
    snapshot = tmp_path / "snapshot"
    key = tmp_path / "key"
    create_recovery_snapshot(project, snapshot, key)

    import aether_engine.archimedes_recovery as recovery

    monkeypatch.setattr(recovery, "_sha256", Mock(return_value="f" * 64))
    with pytest.raises(ValueError, match="integrity verification"):
        verify_and_restore(snapshot, key, tmp_path / "restore")
    assert not (tmp_path / "restore").exists()


def test_recovery_writer_never_overwrites_or_follows_parent_symlink(tmp_path):
    existing = tmp_path / "existing"
    existing.write_text("keep")
    with pytest.raises(FileExistsError):
        _write_new(existing, b"replace")
    assert existing.read_text() == "keep"

    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        _write_new(linked / "data", b"unsafe")
    assert not (outside / "data").exists()


def test_job_queue_rejects_unknown_work_and_does_not_execute_on_submit(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    queue = tmp_path / "jobs"

    with pytest.raises(ValueError, match="Allowed jobs"):
        submit_job(queue, "delete_everything", project)

    job = submit_job(queue, "evaluate", project)
    assert job["status"] == "queued"
    assert job["requires_explicit_run_approval"] is True
    assert len(list(queue.iterdir())) == 1


def test_allowlisted_job_records_verified_result_without_output_dump(
    tmp_path, monkeypatch
):
    project = tmp_path / "project"
    sample_project(project)
    queue = tmp_path / "jobs"
    job = submit_job(queue, "test", project)
    completed = Mock(returncode=0, stdout="passed", stderr="")
    monkeypatch.setattr(
        "aether_engine.archimedes_recovery.subprocess.run",
        Mock(return_value=completed),
    )

    result = run_job(queue, job["job_id"])

    assert result["status"] == "succeeded"
    assert result["exit_code"] == 0
    assert len(result["output_sha256"]) == 64
    assert "output" not in result


def test_node_health_reports_bounded_worker_and_recovery_state(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    recovery_dir = tmp_path / "recovery"
    queue = recovery_dir / "jobs"
    queue.mkdir(parents=True)
    (recovery_dir / "one.recovery.json").write_text(
        json.dumps({
            "format": "aether-archimedes-recovery",
            "schema_version": 1,
        })
    )
    submit_job(queue, "test", project)

    health = node_health(project, recovery_dir=recovery_dir, queue_dir=queue)

    assert health["node_role"] == "ARCHIMEDES_WORKER_RECOVERY"
    assert health["cpu_count"]
    assert health["disk_total_bytes"] > 0
    assert health["physical_memory_bytes"] is None or health["physical_memory_bytes"] > 0
    assert health["snapshot_count"] == 1
    assert health["queued_jobs"] == 1
    assert health["restore_proof"] == "PENDING_NO_RESTORE_DRILL_RECORDED"
    assert health["physical_health"] == "NOT_MEASURED"


def test_restore_proof_requires_successful_full_verification(tmp_path):
    project = tmp_path / "project"
    sample_project(project)
    recovery_dir = tmp_path / "recovery"
    proof_path = recovery_dir / "restore-proof.json"
    recovery_dir.mkdir()
    proof_path.write_text(
        json.dumps({
            "manifest_integrity": "VERIFIED",
            "verified_files": 2,
        })
    )

    health = node_health(project, recovery_dir=recovery_dir)

    assert health["restore_proof"] == "VERIFIED"
