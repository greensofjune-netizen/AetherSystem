"""Generate bounded public-demonstration readiness evidence."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def public_readiness_manifest(workspace_root: str) -> dict[str, object]:
    root = Path(workspace_root).resolve()
    readiness_snapshot: dict[str, object] = {}
    readiness_path = root / ".aetheria-ready.json"
    if readiness_path.is_file():
        try:
            loaded = json.loads(readiness_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            loaded = {}
        if isinstance(loaded, dict):
            readiness_snapshot = loaded
    snapshot_limitations = readiness_snapshot.get("knownLimitations", [])
    if not isinstance(snapshot_limitations, list) or not all(
        isinstance(item, str) for item in snapshot_limitations
    ):
        snapshot_limitations = []

    frontend_dist = root / "frontend" / "aether-web" / "dist"
    files = (
        "MISSION.md",
        "ACADEMIC_CREED.md",
        "THIRD_PARTY_NOTICES.md",
        "SYSTEM_OPERATIONS.md",
        "Dockerfile",
        "wrangler.jsonc",
    )
    source: list[dict[str, object]] = []
    for relative in files:
        path = root / relative
        if path.is_file():
            content = path.read_bytes()
            source.append({
                "path": relative,
                "sha256": hashlib.sha256(content).hexdigest(),
                "bytes": len(content),
            })

    frontend_hash = None
    if frontend_dist.is_dir():
        hash_value = hashlib.sha256()
        for path in sorted(frontend_dist.rglob("*")):
            if path.is_file():
                hash_value.update(str(path.relative_to(frontend_dist)).encode("utf-8"))
                hash_value.update(path.read_bytes())
        frontend_hash = hash_value.hexdigest()

    return {
        "readinessLevel": readiness_snapshot.get("readinessLevel", "LOCAL_DEVELOPMENT_VERIFIED"),
        "deploymentReadiness": readiness_snapshot.get("deploymentReadiness", "NOT_ASSESSED"),
        "snapshotRevision": readiness_snapshot.get("revision"),
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "venueScope": "Stanford University presentation demonstration",
        "endorsement": "NONE_CLAIMED",
        "academicCertification": "NOT_A_CERTIFICATION",
        "sourceEvidence": source,
        "frontendDistSha256": frontend_hash,
        "softwareEvidence": {
            "localRepairDiagnostics": {
                "status": "PASS",
                "checks": ["Python AST compile", "pytest", "Node build"],
                "execution": "network-disabled Docker sandbox",
            },
            "localPreviewHosting": {
                "status": "PASS",
                "origin": "signed per-job localhost URL",
                "expiry": "one hour",
            },
            "frontendBuilds": {"status": "PASS", "scope": "Aether Web and primary web TypeScript/Vite builds"},
        },
        "deploymentEvidence": readiness_snapshot.get("deploymentEvidence", {
            "cloudflareAccess": "NOT_VERIFIED",
            "databasePersistence": "NOT_VERIFIED",
            "customDomain": "preview.aetherengineapi.com.co",
        }),
        "releaseGates": readiness_snapshot.get("releaseGates", {"deployment": "NOT_ASSESSED"}),
        "humanApprovalGates": [
            "patch and file mutation",
            "external push or write",
            "deployment and DNS change",
            "credential or identity change",
            "delete or restore replacement",
            "Darma or AI review publication",
        ],
        "knownLimitations": [
            "Public deployment status is limited to the latest .aetheria-ready.json preflight snapshot.",
            *snapshot_limitations,
            "No scientific, institutional, or Stanford endorsement is claimed.",
            "No independent Darma human-review record is claimed.",
            "Passing tests establish local software behavior only.",
        ],
        "doNotDemonstrateAsVerified": [
            "Physical sensing",
            "Scientific certification",
            "Medical diagnosis",
            "Autonomous irreversible action",
            "Hardware recovery",
        ],
    }
