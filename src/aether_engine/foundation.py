"""Aetheria Foundation Edition status, provenance, and release evidence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class FoundationGate:
    id: str
    title: str
    status: str
    evidence: str


FOUNDATION_GATES = (
    FoundationGate("credits", "Credits and origins", "implemented", "MISSION.md and THIRD_PARTY_NOTICES.md are the local provenance sources."),
    FoundationGate("access", "Preview protection", "external_configuration_required", "Cloudflare Access API returned 403; no Access policy is claimed as active."),
    FoundationGate("persistence", "Durable persistence", "preview_ephemeral", "Azure preview currently uses sqlite:///tmp/aether-preview.db; migration is proven but persistence is not durable across replica replacement."),
    FoundationGate("independent_review", "Independent review", "human_record_required", "A human review record endpoint exists; it does not claim independent review until a named reviewer creates an approved record."),
    FoundationGate("release_record", "Release evidence", "generated", "Build, test, migration, DNS, API, and Azure state are reported only from observable checks."),
    FoundationGate("consent", "Explicit consent", "implemented", "Repair mutations require action-specific human approval; account consent settings are persisted separately."),
)


def foundation_status() -> dict[str, object]:
    return {
        "foundationEdition": True,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "gates": [
            {"id": gate.id, "title": gate.title, "status": gate.status, "evidence": gate.evidence}
            for gate in FOUNDATION_GATES
        ],
        "claimRule": "A gate remains unverified until a corresponding executable check or human record proves it.",
    }


def build_release_manifest(workspace_root: str) -> dict[str, object]:
    root = Path(workspace_root).resolve()
    tracked_sources = (
        "MISSION.md",
        "THIRD_PARTY_NOTICES.md",
        "ACADEMIC_CREED.md",
        "Dockerfile",
        "alembic.ini",
        "wrangler.jsonc",
    )
    files: list[dict[str, object]] = []
    for relative in tracked_sources:
        path = root / relative
        if not path.is_file():
            continue
        content = path.read_bytes()
        files.append({
            "path": relative,
            "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content),
        })
    manifest_bytes = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "release": "Aetheria Foundation Edition",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "manifestSha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "files": files,
        "verifiedClaims": [
            "Frontend build and tests can be reproduced from package scripts.",
            "Fresh SQLite migrations can be reproduced by alembic upgrade head.",
            "Repair mutation endpoints require explicit human approval.",
        ],
        "unverifiedClaims": [
            "Cloudflare Access application protection.",
            "Independent human review of Darma.",
            "Durable cross-revision Azure database persistence.",
        ],
    }
