"""Scoped Scout, Observer, and Reporter tools for Aetheria R&D."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class ApprovalBoundary:
    action: str
    humanApprovalRequired: bool
    reason: str


HUMAN_APPROVAL_BOUNDARIES = (
    ApprovalBoundary("workspace_mutation", True, "Workspace files and settings require action-specific human approval."),
    ApprovalBoundary("external_write", True, "Messages, uploads, pushes, deployments, and remote writes require explicit approval."),
    ApprovalBoundary("cloud_deployment", True, "Azure, Cloudflare, DNS, and Access changes require explicit approval."),
    ApprovalBoundary("credential_change", True, "Secrets, tokens, identities, and account permissions require explicit approval."),
    ApprovalBoundary("delete_or_restore", True, "Deletes and replacements require explicit approval plus a recovery verification plan."),
    ApprovalBoundary("independent_review", True, "Darma output and model judgments require named human review before promotion."),
)


SCOUT_SURFACES = (
    "git_status",
    "git_diff",
    "workspace_inventory",
    "api_routes",
    "foundation_status",
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def scout_workspace(workspace_root: str, scope: str = "baseline") -> dict[str, object]:
    root = Path(workspace_root).resolve()
    normalized_scope = scope.strip().lower() or "baseline"
    if normalized_scope not in {"baseline", "git", "foundation", "api", "full"}:
        raise ValueError("Unknown Scout scope.")

    git_status: list[str] = []
    git_diff_stat: list[str] = []
    if normalized_scope in {"baseline", "git", "full"}:
        git = shutil.which("git")
        if git:
            for args, target in ((["status", "--short"], git_status), (["diff", "--stat"], git_diff_stat)):
                try:
                    result = subprocess.run([git, *args], cwd=str(root), capture_output=True, text=True, timeout=30, check=False)
                    if result.returncode == 0:
                        target.extend(line for line in result.stdout.splitlines() if line.strip())
                    else:
                        target.append("Git command returned a non-zero status.")
                except (OSError, subprocess.TimeoutExpired):
                    target.append("Git command could not run.")

    api_routes: list[str] = []
    if normalized_scope in {"api", "full"}:
        live_api = root / "src" / "aether_api" / "api" / "live.py"
        if live_api.is_file():
            for line in live_api.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped.startswith("@app."):
                    api_routes.append(stripped[:300])

    workspace_inventory: list[str] = []
    if normalized_scope in {"baseline", "foundation", "full"}:
        for relative in ("MISSION.md", "THIRD_PARTY_NOTICES.md", "ACADEMIC_CREED.md", "Dockerfile", "wrangler.jsonc"):
            path = root / relative
            workspace_inventory.append(relative if path.is_file() else f"missing:{relative}")

    evidence = {
        "gitStatus": git_status,
        "gitDiffStat": git_diff_stat,
        "workspaceInventory": workspace_inventory,
        "apiRoutes": api_routes,
    }
    return {
        "tool": "scout",
        "scope": normalized_scope,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "evidence": evidence,
        "evidenceSha256": _sha256_text(json.dumps(evidence, sort_keys=True, separators=(",", ":"))),
        "executedMutations": False,
    }


def observe_state(snapshot: dict[str, object]) -> dict[str, object]:
    return {
        "tool": "observer",
        "observedAt": datetime.now(timezone.utc).isoformat(),
        "snapshot": snapshot,
        "snapshotSha256": _sha256_text(json.dumps(snapshot, sort_keys=True, separators=(",", ":"))),
        "sourceTypes": sorted({str(key) for key in snapshot}),
        "actionsExecuted": False,
        "limits": ["No observation proves hidden state, intent, or future behavior."],
    }


def build_report(title: str, observations: list[dict[str, object]], *, verified: bool = False) -> dict[str, object]:
    clean_title = " ".join(title.strip().split())
    if not clean_title:
        raise ValueError("Report title is required.")
    report = {
        "tool": "reporter",
        "title": clean_title[:300],
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "observations": observations,
        "status": "VERIFIED" if verified else "UNVERIFIED",
        "claimRule": "Verification requires an executable check or a named human-review record.",
        "actionsExecuted": False,
    }
    report["reportSha256"] = _sha256_text(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return report


def approval_matrix() -> dict[str, object]:
    return {
        "humanApprovalRequired": [
            {"action": boundary.action, "reason": boundary.reason}
            for boundary in HUMAN_APPROVAL_BOUNDARIES
        ],
        "autonomousReadOnly": [
            "local health and git inspection",
            "bounded test/build execution",
            "capturing evidence snapshots",
            "generating reports",
        ],
    }
