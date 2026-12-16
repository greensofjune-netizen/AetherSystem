import subprocess
from pathlib import Path

import pytest

from aether_api.preview_worker import PreviewSandboxError, validate_static_preview


def test_static_preview_runs_fixed_validator_in_restricted_docker(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        mount = next(item for item in command if item.startswith("type=bind,"))
        source = mount.split("source=", 1)[1].split(",target=", 1)[0]
        captured["source"] = source
        captured["index"] = Path(source, "index.html").read_text(encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, "static-preview-validated", "")

    validate_static_preview(
        {"index.html": "<h1>Review me</h1><script>alert(1)</script>", "site.css": "h1 { color: red }"},
        runner=fake_run,
    )

    command = captured["command"]
    assert Path(captured["source"]).parent == Path(__file__).resolve().parents[1]
    assert not Path(captured["source"]).exists()
    assert "--network" in command and command[command.index("--network") + 1] == "none"
    assert "--read-only" in command
    assert "--cap-drop" in command and command[command.index("--cap-drop") + 1] == "ALL"
    assert "--memory" in command and command[command.index("--memory") + 1] == "128m"
    assert "--pids-limit" in command and command[command.index("--pids-limit") + 1] == "16"
    assert "--cpus" in command and command[command.index("--cpus") + 1] == "0.5"
    assert captured["index"].startswith("<h1>")
    assert captured["kwargs"]["timeout"] == 20
    assert captured["kwargs"]["check"] is False


def test_static_preview_requires_root_index_and_safe_paths():
    with pytest.raises(PreviewSandboxError, match="index.html"):
        validate_static_preview({"readme.md": "hello"}, runner=lambda *_args, **_kwargs: None)
    with pytest.raises(PreviewSandboxError, match="must not be empty"):
        validate_static_preview({"index.html": " \n\t"}, runner=lambda *_args, **_kwargs: None)
    with pytest.raises(PreviewSandboxError, match="paths must remain"):
        validate_static_preview({"index.html": "ok", "../escape": "no"}, runner=lambda *_args, **_kwargs: None)


def test_static_preview_enforces_file_and_byte_limits():
    many_files = {f"asset-{index}.txt": "x" for index in range(80)}
    many_files["index.html"] = "ok"
    with pytest.raises(PreviewSandboxError, match="too many files"):
        validate_static_preview(many_files, runner=lambda *_args, **_kwargs: None)

    with pytest.raises(PreviewSandboxError, match="256 KB"):
        validate_static_preview(
            {"index.html": "x" * 262_145},
            runner=lambda *_args, **_kwargs: None,
        )


def test_static_preview_reports_docker_failure_without_exposing_process_output():
    def fail(_command, **_kwargs):
        return subprocess.CompletedProcess([], 17, "secret stdout", "private error")

    with pytest.raises(PreviewSandboxError, match="validation failed") as error:
        validate_static_preview({"index.html": "<h1>safe</h1>"}, runner=fail)
    assert "private error" not in str(error.value)
    assert "secret stdout" not in str(error.value)
