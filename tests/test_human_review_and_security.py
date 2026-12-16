from aether_engine import cleanup_preview, security_observer
from aether_engine.demo_security import demo_security_manifest
from aether_engine.human_review import create_human_review_record


def test_human_review_requires_named_reviewer_and_recorded_result():
    record = create_human_review_record(
        "Stanford demonstration reviewer",
        "Darma bounded ambassador and repair scope",
        "needs_revision",
        limitations=("Independent review must remain separate from model output.",),
    )

    assert record["reviewer"] == "Stanford demonstration reviewer"
    assert record["result"] == "needs_revision"
    assert record["toolClaims"]


def test_demo_security_manifest_distinguishes_verified_and_unverified():
    manifest = demo_security_manifest()
    statuses = {check["id"]: check["status"] for check in manifest["checks"]}

    assert statuses["custom_https"] == "PASS"
    assert statuses["api_health_proxy"] == "PARTIAL"
    assert statuses["authenticated_workspace_api"] == "PASS"
    assert statuses["cloudflare_access_policy"] == "BLOCKED"
    assert statuses["durable_application_database"] == "BLOCKED"
    assert statuses["storage_backup_retention"] == "BLOCKED"
    assert manifest["deploymentReadiness"] == "STAGING_BLOCKED"


def test_defender_snapshot_reports_only_bounded_read_only_observations(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(security_observer.platform, "system", lambda: "Windows")
    monkeypatch.setattr(security_observer.shutil, "which", lambda _: "powershell.exe")
    commands = []

    def run(command, **_kwargs):
        commands.append(command)
        return SimpleNamespace(returncode=0, stdout='{"status":"available","antivirusEnabled":true,"realTimeProtectionEnabled":false,"recentDetectionsStatus":"available","recentDetections30Days":2,"path":"secret"}')

    monkeypatch.setattr(security_observer.subprocess, "run", run)
    result = security_observer.defender_snapshot()
    assert result["recentDetections30Days"] == 2
    assert result["realTimeProtectionEnabled"] is False
    assert result["actionsExecuted"] is False
    assert "secret" not in str(result)
    assert "Get-MpThreatDetection" in commands[0][-1]
    assert "Start-MpScan" not in commands[0][-1]


def test_defender_snapshot_fails_closed_when_unavailable(monkeypatch):
    monkeypatch.setattr(security_observer.platform, "system", lambda: "Windows")
    monkeypatch.setattr(security_observer.shutil, "which", lambda _: None)
    result = security_observer.defender_snapshot()
    assert result["status"] == "unavailable"
    assert result["recentDetections30Days"] is None
    assert result["actionsExecuted"] is False


def test_defender_snapshot_does_not_invent_invalid_or_timed_out_data(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(security_observer.platform, "system", lambda: "Windows")
    monkeypatch.setattr(security_observer.shutil, "which", lambda _: "powershell.exe")
    monkeypatch.setattr(security_observer.subprocess, "run", lambda *_args, **_kwargs: SimpleNamespace(
        returncode=0,
        stdout='{"status":"available","antivirusEnabled":"true","recentDetectionsStatus":"available","recentDetections30Days":true}',
    ))
    invalid = security_observer.defender_snapshot()
    assert invalid["antivirusEnabled"] is None
    assert invalid["recentDetections30Days"] is None
    assert invalid["recentDetectionsStatus"] == "unavailable"

    def timeout(*_args, **_kwargs):
        raise security_observer.subprocess.TimeoutExpired("powershell.exe", 20)

    monkeypatch.setattr(security_observer.subprocess, "run", timeout)
    timed_out = security_observer.defender_snapshot()
    assert timed_out["status"] == "unavailable"
    assert timed_out["recentDetections30Days"] is None


def test_cleanup_preview_counts_without_deleting_or_exposing_names(tmp_path, monkeypatch):
    monkeypatch.setattr(cleanup_preview.platform, "system", lambda: "Windows")
    monkeypatch.setenv("TEMP", str(tmp_path))
    item = tmp_path / "private-name.tmp"
    item.write_bytes(b"abc")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "hidden.tmp").write_bytes(b"nested")

    result = cleanup_preview.temporary_files_preview()
    assert result["status"] == "available"
    assert result["fileCount"] == 1
    assert result["totalBytes"] == 3
    assert result["actionsExecuted"] is False
    assert "private-name" not in str(result)
    assert item.read_bytes() == b"abc"
    assert (nested / "hidden.tmp").read_bytes() == b"nested"


def test_cleanup_preview_limits_work_and_reports_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(cleanup_preview.platform, "system", lambda: "Windows")
    monkeypatch.setenv("TEMP", str(tmp_path))
    monkeypatch.setattr(cleanup_preview, "MAX_ENTRIES", 1)
    (tmp_path / "one").write_bytes(b"1")
    (tmp_path / "two").write_bytes(b"2")
    result = cleanup_preview.temporary_files_preview()
    assert result["status"] == "partial"
    assert result["truncated"] is True
    assert result["fileCount"] == 1
    monkeypatch.delenv("TEMP")
    assert cleanup_preview.temporary_files_preview()["status"] == "unavailable"
