"""Approved repair orchestration with named workers and bounded tool access."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepairWorker:
    role: str
    purpose: str
    mode: str


REPAIR_WORKERS = (
    RepairWorker("diagnostician", "Reproduce failures and isolate evidence", "read-only"),
    RepairWorker("patch_designer", "Propose the smallest reversible patch", "approval-required"),
    RepairWorker("test_verifier", "Run compile, unit, build, and browser proof", "bounded-execution"),
    RepairWorker("safety_reviewer", "Check scope, rollback, secrets, and approval", "read-only"),
)


@dataclass(frozen=True)
class ToolAction:
    id: str
    label: str
    risk: str


READ_TOOLS = (
    ToolAction("git_status", "Git status", "read-only"),
    ToolAction("git_diff", "Git diff summary", "read-only"),
    ToolAction("python_compile", "Compile Aether Python modules", "read-only"),
    ToolAction("pytest_rd", "Run R&D and workspace operator tests", "bounded-test"),
    ToolAction("npm_test", "Run Aether web tests", "bounded-test"),
    ToolAction("npm_build", "Build Aether web", "read-only-output"),
    ToolAction("docker_status", "Check Docker daemon", "read-only"),
    ToolAction("playwright_status", "Check Playwright Chromium", "read-only"),
    ToolAction("azure_status", "Check Azure CLI account context", "read-only"),
)


_MUTATION_TOOLS = (
    ToolAction("apply_workspace_patch", "Apply one workspace file patch", "approval-required"),
    ToolAction("git_restore", "Restore one named file", "approval-required-rollback"),
)


TOOL_IDS = frozenset(action.id for action in (*READ_TOOLS, *_MUTATION_TOOLS))


def build_repair_plan(symptom: str) -> dict[str, object]:
    text = " ".join(symptom.lower().split())
    workers = [
        {"role": worker.role, "purpose": worker.purpose, "mode": worker.mode}
        for worker in REPAIR_WORKERS
    ]
    if any(term in text for term in ("api", "500", "backend", "database", "migration")):
        actions = ["git_status", "git_diff", "python_compile", "pytest_rd"]
    elif any(term in text for term in ("browser", "frontend", "ui", "vite", "react")):
        actions = ["git_status", "git_diff", "npm_test", "npm_build", "playwright_status"]
    elif any(term in text for term in ("azure", "subscription", "deployment", "cloud")):
        actions = ["azure_status", "git_status"]
    elif any(term in text for term in ("docker", "preview", "container")):
        actions = ["docker_status", "git_status"]
    else:
        actions = ["git_status", "git_diff", "python_compile", "pytest_rd", "npm_test", "npm_build"]
    return {
        "status": "PROPOSED",
        "symptom": symptom[:2000],
        "workers": workers,
        "actions": actions,
        "mutationTools": [action.id for action in _MUTATION_TOOLS],
        "executed": False,
        "approvalRequired": True,
        "evidenceOnlyUntilApproved": True,
    }


def run_read_only_action(action_id: str, workspace_root: str) -> dict[str, object]:
    if action_id not in {action.id for action in READ_TOOLS}:
        return {"action": action_id, "success": False, "summary": "Unknown or mutation-capable tool."}

    root = Path(workspace_root).resolve()
    commands: dict[str, tuple[list[str], str | None]] = {
        "git_status": (["git", "status", "--short"], None),
        "git_diff": (["git", "diff", "--stat"], None),
        "python_compile": ([r".venv\Scripts\python.exe", "-m", "compileall", "-q", "src/aether_api", "src/aether_engine"], None),
        "pytest_rd": ([r".venv\Scripts\python.exe", "-m", "pytest", "-q", "tests/test_aether_rd.py", "src/aether_api/tests/test_rd_api.py"], None),
        "npm_test": (["npm.cmd", "test"], "frontend/aether-web"),
        "npm_build": (["npm.cmd", "run", "build"], "frontend/aether-web"),
        "docker_status": (["docker", "info", "--format", "{{json .ServerVersion}}"], None),
        "playwright_status": (["npx.cmd", "playwright", "install", "--dry-run", "chromium"], "frontend/aether-web"),
        "azure_status": (["az", "account", "show", "--output", "json"], None),
    }
    command, cwd_relative = commands[action_id]
    cwd = root if cwd_relative is None else (root / cwd_relative).resolve()
    if root not in cwd.parents and cwd != root:
        return {"action": action_id, "success": False, "summary": "Tool command escaped the workspace root."}

    executable = shutil.which(command[0])
    if action_id in {"python_compile", "pytest_rd"}:
        python_executable = root / ".venv" / "Scripts" / "python.exe"
        executable = str(python_executable) if python_executable.is_file() else shutil.which("python")
        command[0] = executable or command[0]
    if executable is None:
        return {"action": action_id, "success": False, "summary": f"Required executable is unavailable: {command[0]}"}

    try:
        result = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"action": action_id, "success": False, "summary": f"Tool execution failed: {error}"}
    return {
        "action": action_id,
        "success": result.returncode == 0,
        "summary": (result.stdout or result.stderr).strip()[:4000],
        "exitCode": result.returncode,
    }
