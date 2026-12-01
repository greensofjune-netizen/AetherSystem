"""Hash-chained Darma Field Lab for bounded curiosity and evidence lineage."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

JOURNAL_VERSION = 1
MAX_ENTRIES = 2_000
MAX_JOURNAL_BYTES = 8 * 1024 * 1024
MAX_TEXT_BYTES = 12_000
STAGES = (
    "idea",
    "observation",
    "hypothesis",
    "design",
    "test",
    "result",
    "reflection",
    "poetry",
)
EVIDENCE_CLASSES = ("OBSERVED", "INFERRED", "UNVERIFIED", "COMPLETED")
SENSITIVE_TERMS = (
    "family archive",
    "family-personal",
    "private personal",
    "password",
    "recovery key",
)
ACTION_TERMS = (
    "print now",
    "stream gcode",
    "start printer",
    "move robot",
    "actuate",
    "upload",
    "publish",
)


class FieldLabError(RuntimeError):
    pass


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _text(value: object, field: str, *, limit: int = MAX_TEXT_BYTES) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FieldLabError(f"{field} must be non-empty text.")
    if len(value.encode("utf-8")) > limit:
        raise FieldLabError(f"{field} exceeds {limit} bytes.")
    if any(term in value.casefold() for term in SENSITIVE_TERMS):
        raise FieldLabError(
            "Private or credential material belongs in the encrypted Darma vault, "
            "not the Field Lab journal."
        )
    return value.strip()


def default_field_lab_path() -> Path:
    configured = os.environ.get("DARMA_FIELD_LAB_FILE")
    if configured:
        return Path(configured).expanduser()
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
        return base / "AetherSystem" / "Darma" / "field-lab.json"
    return (
        Path.home()
        / "Library"
        / "Application Support"
        / "Darma"
        / "FieldLab"
        / "journal.json"
    )


class FieldLabJournal:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser()

    def entries(self) -> list[dict[str, Any]]:
        if self.path.is_symlink():
            raise FieldLabError("Field Lab journal cannot be a symlink.")
        if not self.path.exists():
            return []
        if self.path.stat().st_size > MAX_JOURNAL_BYTES:
            raise FieldLabError("Field Lab journal exceeds the size limit.")
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise FieldLabError("Field Lab journal is invalid.") from error
        if (
            not isinstance(value, dict)
            or value.get("journal_version") != JOURNAL_VERSION
            or not isinstance(value.get("entries"), list)
        ):
            raise FieldLabError("Field Lab journal schema is invalid.")
        previous: str | None = None
        verified = []
        for sequence, entry in enumerate(value["entries"], start=1):
            if not isinstance(entry, dict):
                raise FieldLabError("Field Lab entry is invalid.")
            candidate = dict(entry)
            entry_hash = candidate.pop("entry_sha256", None)
            if (
                candidate.get("sequence") != sequence
                or candidate.get("previous_entry_sha256") != previous
                or not isinstance(entry_hash, str)
                or re.fullmatch(r"[0-9a-f]{64}", entry_hash) is None
                or hashlib.sha256(_canonical(candidate)).hexdigest() != entry_hash
            ):
                raise FieldLabError(
                    f"Field Lab integrity check failed at entry {sequence}."
                )
            candidate["entry_sha256"] = entry_hash
            verified.append(candidate)
            previous = entry_hash
        return verified

    def add(
        self,
        *,
        project_id: str,
        stage: str,
        title: str,
        body: str,
        evidence_class: str = "UNVERIFIED",
        uncertainty: str = "",
        next_question: str = "",
        poetry: str = "",
        parent_entry_id: str | None = None,
        artifacts: list[dict[str, Any]] | None = None,
        project_root: str | Path,
    ) -> dict[str, Any]:
        if project_id != "T-FARM-001" and (
            not isinstance(project_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,63}", project_id)
        ):
            raise FieldLabError("project_id is invalid.")
        if stage not in STAGES:
            raise FieldLabError("Field Lab stage is invalid.")
        if evidence_class not in EVIDENCE_CLASSES:
            raise FieldLabError("Field Lab evidence class is invalid.")
        clean_title = _text(title, "title", limit=240)
        clean_body = _text(body, "body")
        clean_uncertainty = (
            _text(uncertainty, "uncertainty", limit=4_000)
            if uncertainty
            else ""
        )
        clean_question = (
            _text(next_question, "next_question", limit=1_000)
            if next_question
            else ""
        )
        clean_poetry = _text(poetry, "poetry", limit=4_000) if poetry else ""
        if stage == "poetry" and evidence_class != "UNVERIFIED":
            raise FieldLabError("Poetry is creative reflection, not factual evidence.")
        if evidence_class == "COMPLETED":
            raise FieldLabError(
                "Completion requires separate artifact or test evidence."
            )
        entries = self.entries()
        if len(entries) >= MAX_ENTRIES:
            raise FieldLabError("Field Lab entry capacity has been reached.")
        if parent_entry_id is not None and not any(
            entry["entry_id"] == parent_entry_id for entry in entries
        ):
            raise FieldLabError("Parent Field Lab entry does not exist.")
        artifact_records = self._artifacts(project_root, artifacts or [])
        record: dict[str, Any] = {
            "sequence": len(entries) + 1,
            "entry_id": str(uuid4()),
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "project_id": project_id,
            "stage": stage,
            "evidence_class": evidence_class,
            "title": clean_title,
            "body": clean_body,
            "poetry": clean_poetry,
            "poetry_is_measurement": False,
            "uncertainty": clean_uncertainty,
            "next_question": clean_question,
            "parent_entry_id": parent_entry_id,
            "artifacts": artifact_records,
            "action_status": "NO_ACTION_PROPOSED_OR_EXECUTED",
            "previous_entry_sha256": (
                entries[-1]["entry_sha256"] if entries else None
            ),
        }
        record["entry_sha256"] = hashlib.sha256(_canonical(record)).hexdigest()
        entries.append(record)
        self._write(entries)
        return record

    def _artifacts(
        self, project_root: str | Path, artifacts: list[dict[str, Any]]
    ) -> list[dict[str, str]]:
        root = Path(project_root).expanduser().resolve()
        if not root.is_dir():
            raise FieldLabError("Field Lab project root is unavailable.")
        if len(artifacts) > 20:
            raise FieldLabError("At most 20 artifact references are allowed.")
        records = []
        for artifact in artifacts:
            if not isinstance(artifact, dict) or set(artifact) != {"path", "role"}:
                raise FieldLabError("Artifact references require path and role.")
            role = _text(artifact["role"], "artifact role", limit=120)
            relative = Path(artifact["path"])
            if relative.is_absolute() or ".." in relative.parts:
                raise FieldLabError("Artifact path must stay inside the project.")
            path = (root / relative).resolve()
            try:
                path.relative_to(root)
            except ValueError as error:
                raise FieldLabError("Artifact path escapes the project.") from error
            if path.is_symlink() or not path.is_file():
                raise FieldLabError("Artifact is missing or is a symlink.")
            if any(part.casefold() in {"vault", "family", "personal"} for part in relative.parts):
                raise FieldLabError(
                    "Private vault/family artifacts cannot enter the Field Lab."
                )
            records.append({
                "role": role,
                "relative_path": relative.as_posix(),
                "sha256": _hash(path),
            })
        return records

    def questions(self) -> list[dict[str, Any]]:
        return [
            {
                "entry_id": entry["entry_id"],
                "project_id": entry["project_id"],
                "question": entry["next_question"],
                "stage": entry["stage"],
                "status": "UNRESOLVED",
            }
            for entry in reversed(self.entries())
            if entry.get("next_question")
        ][:50]

    def lineage(self, entry_id: str) -> list[dict[str, Any]]:
        by_id = {entry["entry_id"]: entry for entry in self.entries()}
        if entry_id not in by_id:
            raise FieldLabError("Field Lab lineage entry does not exist.")
        chain = []
        current = by_id[entry_id]
        while current is not None:
            chain.append({
                "entry_id": current["entry_id"],
                "stage": current["stage"],
                "title": current["title"],
                "evidence_class": current["evidence_class"],
                "artifacts": current["artifacts"],
            })
            parent = current.get("parent_entry_id")
            current = by_id[parent] if isinstance(parent, str) else None
        chain.reverse()
        return chain

    def promote_for_review(
        self, entry_id: str, *, action_requested: str, human_approved: bool
    ) -> dict[str, Any]:
        if human_approved is not True:
            raise FieldLabError(
                "Action-specific human approval is required for promotion."
            )
        action = _text(action_requested, "action_requested", limit=500)
        if any(term in action.casefold() for term in ACTION_TERMS):
            raise FieldLabError(
                "Live hardware, print, upload, and publish actions are blocked."
            )
        if entry_id not in {entry["entry_id"] for entry in self.entries()}:
            raise FieldLabError("Field Lab entry does not exist.")
        return {
            "entry_id": entry_id,
            "review_status": "HUMAN_REVIEW_REQUESTED_NOT_EXECUTED",
            "action_requested": action,
            "human_approved": True,
            "execution_performed": False,
            "next_step": "Inspect the device, profile, interlocks, and bounded plan.",
        }

    def daily_brief(self) -> dict[str, Any]:
        entries = self.entries()[-100:]
        completed = [
            entry for entry in entries
            if entry["evidence_class"] == "COMPLETED"
            or entry["stage"] == "result"
        ]
        learned = [
            entry for entry in entries
            if entry["stage"] in {"observation", "reflection"}
        ]
        uncertain = [
            entry for entry in entries
            if entry["evidence_class"] in {"INFERRED", "UNVERIFIED"}
            or entry.get("uncertainty")
        ]
        questions = self.questions()
        sentences = [
            "Completed: "
            + (
                "; ".join(entry["title"] for entry in completed[-3:])
                if completed
                else "none newly completed"
            ),
            "Learned: "
            + (
                "; ".join(entry["title"] for entry in learned[-3:])
                if learned
                else "no new bounded observation"
            ),
            "Uncertain: "
            + (
                "; ".join(entry["title"] for entry in uncertain[-3:])
                if uncertain
                else "none in the current view"
            ),
            "Next experiment: "
            + (
                questions[0]["question"]
                if questions
                else "choose a small falsifiable question"
            ),
        ]
        return {
            "spoken_brief": ". ".join(sentences).rstrip(".") + ".",
            "completed_count": len(completed),
            "learned_count": len(learned),
            "uncertain_count": len(uncertain),
            "question_count": len(questions),
            "imagination_limit": "UNCAPPED_WITHIN_TEXT_AND_MEMORY_BOUNDS",
            "action_execution": "BLOCKED",
        }

    def _write(self, entries: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "nt":
            self.path.parent.chmod(0o700)
        if self.path.is_symlink():
            raise FieldLabError("Field Lab journal cannot be a symlink.")
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{self.path.name}.", dir=self.path.parent
        )
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                json.dump(
                    {"journal_version": JOURNAL_VERSION, "entries": entries},
                    output,
                    indent=2,
                    sort_keys=True,
                )
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            temporary.chmod(0o600)
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
