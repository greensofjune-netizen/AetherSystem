"""Local Docker sandbox for static, non-executing workspace previews."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any
from uuid import uuid4

PREVIEW_IMAGE = "python:3.15-slim"
MAX_PREVIEW_FILES = 80
MAX_PREVIEW_BYTES = 262_144
MAX_PREVIEW_PATH = 512
_SANDBOX_SCRIPT = (
    "from html.parser import HTMLParser; from pathlib import Path; import sys; "
    "p=Path('/workspace/index.html'); "
    "p.is_file() or sys.exit(2); "
    "data=p.read_text(encoding='utf-8'); "
    "parser=HTMLParser(); parser.feed(data); parser.close(); "
    "print('static-preview-validated')"
)


class PreviewSandboxError(RuntimeError):
    """Raised when a static workspace snapshot is unsafe or cannot be checked."""


def normalize_preview_snapshot(snapshot: Any) -> dict[str, str]:
    if not isinstance(snapshot, dict) or not snapshot:
        raise PreviewSandboxError("Preview snapshot is empty or invalid.")
    if len(snapshot) > MAX_PREVIEW_FILES:
        raise PreviewSandboxError("Preview snapshot has too many files.")

    normalized: dict[str, str] = {}
    total_bytes = 0
    for raw_path, content in snapshot.items():
        if (
            not isinstance(raw_path, str)
            or not raw_path
            or len(raw_path) > MAX_PREVIEW_PATH
            or "\\" in raw_path
            or not isinstance(content, str)
        ):
            raise PreviewSandboxError("Preview snapshot contains an invalid file.")
        path = PurePosixPath(raw_path)
        if path.is_absolute() or not path.parts or ".." in path.parts or str(path) != raw_path:
            raise PreviewSandboxError("Preview file paths must remain inside the workspace.")
        total_bytes += len(content.encode("utf-8"))
        if total_bytes > MAX_PREVIEW_BYTES:
            raise PreviewSandboxError("Preview snapshot exceeds the 256 KB limit.")
        normalized[raw_path] = content

    if "index.html" not in normalized:
        raise PreviewSandboxError("A workspace-root index.html is required for preview.")
    if not normalized["index.html"].strip():
        raise PreviewSandboxError("The workspace-root index.html must not be empty.")
    return normalized


def validate_static_preview(
    snapshot: Any,
    *,
    runner=subprocess.run,
) -> None:
    """Validate static HTML in an isolated container without executing project code."""
    files = normalize_preview_snapshot(snapshot)
    workspace_root = Path(
        os.environ.get("AETHER_SANDBOX_ROOT", Path(__file__).resolve().parents[2])
    ).resolve()
    sandbox_directory = workspace_root / f".aether-preview-{uuid4().hex}"
    try:
        sandbox_directory.mkdir()
    except OSError as error:
        raise PreviewSandboxError("The local preview sandbox temp directory is unavailable.") from error

    try:
        root = sandbox_directory.resolve()
        if workspace_root not in root.parents:
            raise PreviewSandboxError("Preview sandbox temp directory must stay inside the workspace.")
        for relative_path, content in files.items():
            destination = (root / PurePosixPath(relative_path)).resolve()
            if root not in destination.parents:
                raise PreviewSandboxError("Preview file path escaped its workspace snapshot.")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8")

        command = [
            "docker", "run", "--rm",
            "--network", "none",
            "--read-only",
            "--pids-limit", "16",
            "--memory", "128m",
            "--cpus", "0.5",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,source={root},target=/workspace,readonly",
            "--user", "65534:65534",
            PREVIEW_IMAGE,
            "python", "-c", _SANDBOX_SCRIPT,
        ]
        try:
            result = runner(
                command,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise PreviewSandboxError("The local preview sandbox is unavailable or timed out.") from error
        if result.returncode != 0:
            raise PreviewSandboxError("Static preview validation failed in the sandbox.")
    except OSError as error:
        raise PreviewSandboxError("The local preview sandbox could not prepare its snapshot.") from error
    finally:
        try:
            shutil.rmtree(sandbox_directory)
        except OSError as error:
            raise PreviewSandboxError("The local preview sandbox temp directory could not be cleaned up.") from error
