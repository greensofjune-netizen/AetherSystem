"""Encrypted versioned project recovery and bounded Archimedes worker operations."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken

RECOVERY_FORMAT = "aether-archimedes-recovery"
RECOVERY_VERSION = 1
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_ENVELOPE_BYTES = 768 * 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_JOB_LOG_BYTES = 2 * 1024 * 1024
EXCLUDED_PATHS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    ".aether-backups",
    "DarmaVault",
    "FieldLab",
    "family",
    "private-personal",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp", ".log"}
SECRET_NAMES = {
    ".env",
    ".env.local",
    "archimedes.darma-key.txt",
    "vault-meta.json",
    "vault-recovery.json",
    "vault-index.enc",
    "journal.json",
}
JOB_COMMANDS = {
    "test": [sys.executable, "-m", "pytest", "-q"],
    "lint": [sys.executable, "-m", "ruff", "check", "src", "tests"],
    "build": [sys.executable, "build_darma.py", "--portable"],
    "evaluate": [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "tests/test_darma_evaluation.py",
        "tests/test_matrix_evidence_ledger.py",
    ],
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _selected_files(project: Path, extra_files: Sequence[Path]) -> list[Path]:
    project = project.resolve()
    selected: list[Path] = []
    for path in project.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(project)
        if any(part in EXCLUDED_PATHS for part in relative.parts):
            continue
        if path.name in SECRET_NAMES or path.suffix.lower() in EXCLUDED_SUFFIXES:
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        selected.append(path)
    for requested in extra_files:
        path = requested.expanduser().resolve()
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Additional recovery file is unavailable: {requested}")
        try:
            path.relative_to(project)
        except ValueError as error:
            raise ValueError("Additional recovery files must be inside the project.") from error
        if path not in selected:
            selected.append(path)
    return sorted(selected, key=lambda item: item.relative_to(project).as_posix())


def _write_new(path: Path, payload: bytes) -> None:
    if path.parent.is_symlink():
        raise ValueError(
            f"Refusing to write through a symlinked directory: {path.parent}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Refusing to overwrite recovery file: {path}")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def create_recovery_snapshot(
    project: Path,
    output: Path,
    key_file: Path,
    *,
    extra_files: Sequence[Path] = (),
) -> dict[str, object]:
    root = project.expanduser().resolve()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Project root must be an existing non-symlink directory.")
    if root == Path.root:
        raise ValueError("Filesystem root cannot be used as a recovery project.")
    key = Fernet.generate_key()
    with tempfile.TemporaryDirectory(prefix="archimedes-recovery-") as temporary:
        archive = Path(temporary) / "snapshot.zip"
        manifest: list[dict[str, object]] = []
        with zipfile.ZipFile(
            archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as bundle:
            for source in _selected_files(root, extra_files):
                relative = source.relative_to(root).as_posix()
                digest = _sha256(source)
                bundle.write(source, relative)
                manifest.append({
                    "path": relative,
                    "bytes": source.stat().st_size,
                    "sha256": digest,
                })
            manifest_payload = {
                "format": RECOVERY_FORMAT,
                "schema_version": RECOVERY_VERSION,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "platform": platform.system(),
                "files": manifest,
            }
            bundle.writestr(
                "ARCHIMEDES_MANIFEST.json",
                json.dumps(
                    manifest_payload,
                    ensure_ascii=True,
                    indent=2,
                    sort_keys=True,
                ),
            )
        archive_bytes = archive.read_bytes()
        if len(archive_bytes) > MAX_ARCHIVE_BYTES:
            raise ValueError("Recovery archive exceeds the 512 MiB limit.")
        encrypted = Fernet(key).encrypt(archive_bytes)
        envelope = {
            "format": RECOVERY_FORMAT,
            "schema_version": RECOVERY_VERSION,
            "cipher": "Fernet",
            "created_at_utc": manifest_payload["created_at_utc"],
            "payload_sha256": hashlib.sha256(encrypted).hexdigest(),
            "file_count": len(manifest),
            "payload": encrypted.decode("ascii"),
        }
    serialized = json.dumps(envelope, indent=2, sort_keys=True).encode() + b"\n"
    _write_new(key_file, key + b"\n")
    try:
        _write_new(output, serialized)
    except BaseException:
        key_file.unlink(missing_ok=True)
        raise
    return {
        "snapshot": str(output),
        "key_file": str(key_file),
        "file_count": len(manifest),
        "payload_sha256": envelope["payload_sha256"],
        "created_at_utc": envelope["created_at_utc"],
    }


def _decrypt_snapshot(path: Path, key_file: Path) -> tuple[Path, list[dict[str, object]]]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ENVELOPE_BYTES:
        raise ValueError("Recovery snapshot is missing, symlinked, or too large.")
    if key_file.is_symlink() or not key_file.is_file() or key_file.stat().st_size > 1024:
        raise ValueError("Recovery key is missing, symlinked, or too large.")
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Recovery envelope is invalid.") from error
    if (
        not isinstance(envelope, dict)
        or envelope.get("format") != RECOVERY_FORMAT
        or envelope.get("schema_version") != RECOVERY_VERSION
        or envelope.get("cipher") != "Fernet"
        or not isinstance(envelope.get("payload"), str)
        or not isinstance(envelope.get("payload_sha256"), str)
    ):
        raise ValueError("Recovery envelope schema is invalid.")
    token = envelope["payload"].encode("ascii")
    if hashlib.sha256(token).hexdigest() != envelope["payload_sha256"]:
        raise ValueError("Recovery payload integrity check failed.")
    try:
        archive_bytes = Fernet(key_file.read_bytes().strip()).decrypt(token)
    except (OSError, ValueError, InvalidToken) as error:
        raise ValueError("Recovery key is invalid or does not match.") from error
    temporary = Path(tempfile.mkdtemp(prefix="archimedes-restore-read-"))
    archive = temporary / "snapshot.zip"
    archive.write_bytes(archive_bytes)
    try:
        with zipfile.ZipFile(archive) as bundle:
            manifest_bytes = bundle.read("ARCHIMEDES_MANIFEST.json")
            manifest = json.loads(manifest_bytes)
            if (
                not isinstance(manifest, dict)
                or manifest.get("format") != RECOVERY_FORMAT
                or manifest.get("schema_version") != RECOVERY_VERSION
                or not isinstance(manifest.get("files"), list)
                or not 1 <= len(manifest["files"]) <= 20_000
            ):
                raise ValueError("Recovery manifest schema is invalid.")
            return temporary, manifest["files"]
    except (KeyError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        shutil.rmtree(temporary)
        raise ValueError("Decrypted recovery archive is invalid.") from error


def verify_and_restore(
    snapshot: Path, key_file: Path, destination: Path
) -> dict[str, object]:
    requested_target = destination.expanduser()
    if requested_target.is_symlink():
        raise ValueError("Restore destination cannot be a symlink.")
    target = requested_target.resolve()
    if target.exists() and any(target.iterdir()):
        raise ValueError("Restore destination must not be an existing non-empty directory.")
    temporary: Path | None = None
    target_created = not target.exists()
    target.mkdir(parents=True, exist_ok=True)
    try:
        temporary, manifest = _decrypt_snapshot(snapshot, key_file)
    except BaseException:
        if target_created:
            target.rmdir()
        raise
    verified = 0
    archive_path = temporary / "snapshot.zip"
    try:
        with zipfile.ZipFile(archive_path) as bundle:
            members = {
                member.filename: member
                for member in bundle.infolist()
                if member.filename != "ARCHIMEDES_MANIFEST.json"
            }
            if set(members) != {entry["path"] for entry in manifest}:
                raise ValueError("Recovery manifest does not match archive members.")
            for entry in manifest:
                if (
                    not isinstance(entry, dict)
                    or not isinstance(entry.get("path"), str)
                    or not isinstance(entry.get("sha256"), str)
                    or type(entry.get("bytes")) is not int
                    or not 0 <= entry["bytes"] <= MAX_FILE_BYTES
                ):
                    raise ValueError("Recovery manifest entry is invalid.")
                relative = Path(entry["path"])
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError("Recovery manifest contains an unsafe path.")
                extracted = target / relative
                extracted.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry["path"]) as source, extracted.open("wb") as output:
                    shutil.copyfileobj(source, output)
                if (
                    extracted.stat().st_size != entry["bytes"]
                    or _sha256(extracted) != entry["sha256"]
                ):
                    raise ValueError(
                        f"Restored file failed integrity verification: {entry['path']}"
                    )
                verified += 1
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    finally:
        if temporary is not None:
            shutil.rmtree(temporary, ignore_errors=True)
    return {
        "destination": str(target),
        "verified_files": verified,
        "manifest_integrity": "VERIFIED",
    }


def node_health(
    project: Path, *, recovery_dir: Path | None = None, queue_dir: Path | None = None
) -> dict[str, object]:
    recovery = recovery_dir or project / ".archimedes-recovery"
    queue = queue_dir or recovery / "jobs"
    disk = shutil.disk_usage(project)
    snapshots: list[Path] = []
    invalid_snapshots = 0
    if recovery.is_dir() and not recovery.is_symlink():
        for path in recovery.glob("*.json"):
            if path.name == "restore-proof.json" or path.is_symlink() or not path.is_file():
                continue
            try:
                envelope = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError):
                invalid_snapshots += 1
                continue
            if (
                isinstance(envelope, dict)
                and envelope.get("format") == RECOVERY_FORMAT
                and envelope.get("schema_version") == RECOVERY_VERSION
            ):
                snapshots.append(path)
    snapshots.sort(key=lambda path: path.stat().st_mtime)
    jobs = []
    invalid_jobs = 0
    if queue.is_dir() and not queue.is_symlink():
        for path in queue.glob("*.json"):
            try:
                jobs.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, UnicodeError, json.JSONDecodeError):
                invalid_jobs += 1
    memory_bytes = _physical_memory_bytes()
    proof_path = recovery / "restore-proof.json"
    restore_proof = "PENDING_NO_RESTORE_DRILL_RECORDED"
    if proof_path.is_file() and not proof_path.is_symlink():
        try:
            proof = json.loads(proof_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            restore_proof = "FAILED_INVALID_PROOF_RECORD"
        else:
            restore_proof = (
                "VERIFIED"
                if proof.get("manifest_integrity") == "VERIFIED"
                and type(proof.get("verified_files")) is int
                and proof["verified_files"] > 0
                else "FAILED_INCOMPLETE_PROOF_RECORD"
            )
    return {
        "node_role": "ARCHIMEDES_WORKER_RECOVERY",
        "platform": platform.system(),
        "cpu_count": os.cpu_count(),
        "physical_memory_bytes": memory_bytes,
        "disk_total_bytes": disk.total,
        "disk_free_bytes": disk.free,
        "snapshot_count": len(snapshots),
        "invalid_snapshot_records": invalid_snapshots,
        "latest_snapshot": snapshots[-1].name if snapshots else None,
        "latest_snapshot_age_seconds": (
            round(datetime.now().timestamp() - snapshots[-1].stat().st_mtime)
            if snapshots
            else None
        ),
        "queued_jobs": sum(job.get("status") == "queued" for job in jobs),
        "running_jobs": sum(job.get("status") == "running" for job in jobs),
        "invalid_job_records": invalid_jobs,
        "restore_proof": restore_proof,
        "physical_health": "NOT_MEASURED",
    }


def _physical_memory_bytes() -> int | None:
    if sys.platform == "win32":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("memory_load", ctypes.c_ulong),
                ("total_physical", ctypes.c_ulonglong),
                ("available_physical", ctypes.c_ulonglong),
                ("total_page_file", ctypes.c_ulonglong),
                ("available_page_file", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("available_virtual", ctypes.c_ulonglong),
                ("available_extended_virtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        return (
            int(status.total_physical)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            else None
        )
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        return int(pages) * int(page_size)
    except (AttributeError, OSError, TypeError, ValueError):
        return None


def submit_job(queue_dir: Path, kind: str, project: Path) -> dict[str, object]:
    if kind not in JOB_COMMANDS:
        raise ValueError(
            f"Unknown worker job. Allowed jobs: {', '.join(sorted(JOB_COMMANDS))}."
        )
    queue_dir.mkdir(parents=True, exist_ok=True)
    if queue_dir.is_symlink():
        raise ValueError("Job queue directory cannot be a symlink.")
    job = {
        "job_id": str(uuid4()),
        "kind": kind,
        "project": str(project.resolve()),
        "status": "queued",
        "submitted_at_utc": datetime.now(timezone.utc).isoformat(),
        "requires_explicit_run_approval": True,
    }
    destination = queue_dir / f"{job['job_id']}.json"
    _write_new(destination, json.dumps(job, indent=2, sort_keys=True).encode())
    return job


def run_job(queue_dir: Path, job_id: str) -> dict[str, object]:
    if (
        not isinstance(job_id, str)
        or len(job_id) != 36
        or not all(character in "0123456789abcdef-" for character in job_id)
    ):
        raise ValueError("Job ID is invalid.")
    path = queue_dir / f"{job_id}.json"
    if queue_dir.is_symlink():
        raise ValueError("Job queue directory cannot be a symlink.")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Queued job is missing or is a symlink.")
    job = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(job, dict) or job.get("status") != "queued":
        raise ValueError("Only queued jobs may run.")
    kind = job.get("kind")
    if kind not in JOB_COMMANDS:
        raise ValueError("Queued job is not allowlisted.")
    project = Path(str(job.get("project"))).resolve()
    if not (project / "pyproject.toml").is_file():
        raise ValueError("Queued job project is unavailable.")
    job["status"] = "running"
    job["started_at_utc"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(job, indent=2, sort_keys=True))
    started = datetime.now(timezone.utc)
    try:
        result = subprocess.run(
            JOB_COMMANDS[kind],
            cwd=project,
            check=False,
            capture_output=True,
            text=True,
            timeout=600 if kind != "build" else 900,
        )
        output = (result.stdout + "\n" + result.stderr).encode("utf-8")
        job["status"] = "succeeded" if result.returncode == 0 else "failed"
        job["exit_code"] = result.returncode
        job["output_sha256"] = hashlib.sha256(output).hexdigest()
        job["output_bytes"] = min(len(output), MAX_JOB_LOG_BYTES)
    except subprocess.TimeoutExpired as error:
        job["status"] = "failed"
        job["exit_code"] = None
        job["output_sha256"] = hashlib.sha256(
            (str(error)[:MAX_JOB_LOG_BYTES]).encode()
        ).hexdigest()
        job["output_bytes"] = 0
    job["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    job["duration_ms"] = round(
        (datetime.now(timezone.utc) - started).total_seconds() * 1000, 2
    )
    path.write_text(json.dumps(job, indent=2, sort_keys=True))
    return job


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Archimedes recovery and worker tools.")
    commands = parser.add_subparsers(dest="command", required=True)
    snapshot = commands.add_parser("snapshot")
    snapshot.add_argument("--project", type=Path, required=True)
    snapshot.add_argument("--output", type=Path, required=True)
    snapshot.add_argument("--key-file", type=Path, required=True)
    restore = commands.add_parser("restore")
    restore.add_argument("--snapshot", type=Path, required=True)
    restore.add_argument("--key-file", type=Path, required=True)
    restore.add_argument("--destination", type=Path, required=True)
    restore.add_argument(
        "--proof-file",
        type=Path,
        help="Optional owner-only proof record written only after full verification.",
    )
    health = commands.add_parser("health")
    health.add_argument("--project", type=Path, required=True)
    submit = commands.add_parser("submit-job")
    submit.add_argument("--project", type=Path, required=True)
    submit.add_argument("--queue-dir", type=Path, required=True)
    submit.add_argument("--kind", choices=sorted(JOB_COMMANDS), required=True)
    run = commands.add_parser("run-job")
    run.add_argument("--queue-dir", type=Path, required=True)
    run.add_argument("--job-id", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "snapshot":
            result = create_recovery_snapshot(
                args.project, args.output, args.key_file
            )
        elif args.command == "restore":
            result = verify_and_restore(
                args.snapshot, args.key_file, args.destination
            )
            if args.proof_file:
                proof = {
                    **result,
                    "verified_at_utc": datetime.now(timezone.utc).isoformat(),
                }
                _write_new(
                    args.proof_file,
                    json.dumps(proof, indent=2, sort_keys=True).encode(),
                )
        elif args.command == "health":
            result = node_health(args.project)
        elif args.command == "submit-job":
            result = submit_job(args.queue_dir, args.kind, args.project)
        else:
            result = run_job(args.queue_dir, args.job_id)
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Archimedes recovery operation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
