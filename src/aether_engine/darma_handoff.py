"""Encrypted, conflict-blocking task/event handoffs between Darma laptops."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from cryptography.fernet import Fernet, InvalidToken

from .database import AetherStore

HANDOFF_SCHEMA_VERSION = 1
HANDOFF_SUFFIX = ".darma-handoff.json"
KEY_SUFFIX = ".darma-key"
MAX_HANDOFF_BYTES = 32 * 1024 * 1024


def _write_new_file(path: Path, payload: bytes, *, mode: int) -> None:
    path = path.expanduser()
    if path.parent.is_symlink():
        raise ValueError(f"Refusing to write through a symlinked directory: {path.parent}")
    if path.is_symlink() or path.exists():
        raise FileExistsError(f"Refusing to overwrite existing handoff file: {path}")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def create_handoff(
    store: AetherStore, destination: str | Path, key_file: str | Path
) -> dict[str, object]:
    destination_path = Path(destination).expanduser()
    key_path = Path(key_file).expanduser()
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key = Fernet.generate_key()
    payload = {
        "schema_version": 1,
        **store.export_data(),
        "exported_at": _current_timestamp(),
    }
    token = Fernet(key).encrypt(_canonical_json(payload))
    content_hash = hashlib.sha256(token).hexdigest()
    envelope = {
        "format": "aether-darma-handoff",
        "schema_version": HANDOFF_SCHEMA_VERSION,
        "cipher": "Fernet",
        "payload_sha256": content_hash,
        "payload": token.decode("ascii"),
        "transport": {
            "key_file_separate": True,
            "conflict_policy": "block_and_preserve",
            "network_required": False,
        },
    }
    serialized = json.dumps(envelope, indent=2, sort_keys=True) + "\n"
    _write_new_file(key_path, key + b"\n", mode=0o600)
    try:
        _write_new_file(
            destination_path, serialized.encode("utf-8"), mode=0o600
        )
    except BaseException:
        key_path.unlink(missing_ok=True)
        raise
    return {
        "handoff": str(destination_path),
        "key_file": str(key_path),
        "payload_sha256": content_hash,
        "task_count": len(payload["tasks"]),
        "event_count": len(payload["events"]),
    }


def read_handoff(path: str | Path, key_file: str | Path) -> dict[str, Any]:
    handoff_path = Path(path).expanduser()
    key_path = Path(key_file).expanduser()
    if handoff_path.is_symlink() or not handoff_path.is_file():
        raise ValueError("Handoff is missing or is a symlink.")
    if key_path.is_symlink() or not key_path.is_file():
        raise ValueError("Handoff key file is missing or is a symlink.")
    if handoff_path.stat().st_size > MAX_HANDOFF_BYTES:
        raise ValueError("Handoff exceeds the 32 MiB transfer limit.")
    if key_path.stat().st_size > 1024:
        raise ValueError("Handoff key file exceeds the 1 KiB limit.")
    try:
        envelope = json.loads(handoff_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Handoff envelope could not be read.") from error
    if (
        not isinstance(envelope, dict)
        or envelope.get("format") != "aether-darma-handoff"
        or envelope.get("schema_version") != HANDOFF_SCHEMA_VERSION
        or envelope.get("cipher") != "Fernet"
        or not isinstance(envelope.get("payload"), str)
        or not isinstance(envelope.get("payload_sha256"), str)
    ):
        raise ValueError("Handoff envelope schema is invalid.")
    token = envelope["payload"].encode("ascii", errors="strict")
    if hashlib.sha256(token).hexdigest() != envelope["payload_sha256"]:
        raise ValueError("Handoff payload integrity check failed.")
    try:
        key = key_path.read_bytes().strip()
        decrypted = Fernet(key).decrypt(token)
    except (OSError, ValueError, InvalidToken) as error:
        raise ValueError("Handoff key is invalid or does not match.") from error
    try:
        payload = json.loads(decrypted.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Decrypted handoff payload is invalid.") from error
    AetherStore.validate_export(payload)
    return payload


def merge_handoff(
    store: AetherStore, path: str | Path, key_file: str | Path
) -> dict[str, object]:
    return store.merge_data(read_handoff(path, key_file))


def transfer_handoff(
    handoff: Path,
    *,
    destination: str,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> None:
    if (
        not destination
        or destination.startswith("-")
        or any(character in destination for character in ("\n", "\r", "\0"))
    ):
        raise ValueError("SCP destination must be a non-empty single-line value.")
    if handoff.is_symlink() or not handoff.is_file():
        raise ValueError(f"Transfer source is missing or is a symlink: {handoff}")
    runner(
        [
            "scp",
            "-p",
            "-o",
            "BatchMode=yes",
            str(handoff),
            destination,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Encrypt, transfer, or merge a Darma task/event handoff."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export")
    export.add_argument("--database", type=Path, required=True)
    export.add_argument("--output", type=Path, required=True)
    export.add_argument("--key-file", type=Path, required=True)
    export.add_argument(
        "--scp-destination",
        help="Optional explicit SCP destination for the handoff and separate key file.",
    )
    merge = commands.add_parser("merge")
    merge.add_argument("--database", type=Path, required=True)
    merge.add_argument("--handoff", type=Path, required=True)
    merge.add_argument("--key-file", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "export":
            report = create_handoff(
                AetherStore(args.database), args.output, args.key_file
            )
            if args.scp_destination:
                transfer_handoff(
                    args.output,
                    destination=args.scp_destination,
                )
                print(
                    "Encrypted handoff transferred. Transfer the key file through "
                    "a separate trusted channel.",
                    file=sys.stderr,
                )
            print(json.dumps(report, sort_keys=True))
        else:
            report = merge_handoff(
                AetherStore(args.database), args.handoff, args.key_file
            )
            print(json.dumps(report, sort_keys=True))
    except (
        OSError,
        UnicodeError,
        ValueError,
        subprocess.SubprocessError,
    ) as error:
        print(f"Darma handoff failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
