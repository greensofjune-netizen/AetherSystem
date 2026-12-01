"""Password-protected private Darma collections with no plaintext index."""

from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

VAULT_VERSION = 1
MAX_ITEM_BYTES = 32 * 1024 * 1024
COLLECTIONS = (
    "important-documents",
    "telemetry-graphs",
    "robotics-artifacts",
    "family-personal",
    "historical-archives",
    "workload-transfers",
)


def _derive(password: str, salt: bytes) -> bytes:
    if not password or not password.strip():
        raise ValueError("Password cannot be empty.")
    return Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(
        password.encode("utf-8")
    )


def _secure_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.parent.is_symlink() or path.exists() or path.is_symlink():
        raise FileExistsError(f"Refusing to overwrite vault file: {path}")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def default_vault_directory() -> Path:
    override = os.environ.get("DARMA_VAULT_DIR")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        appdata = Path(os.environ.get("APPDATA", str(Path.home())))
        return appdata / "AetherSystem" / "DarmaVault"
    return Path.home() / "Library" / "Application Support" / "Darma" / "Vault"


class DarmaPrivateVault:
    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory).expanduser()
        if self.directory.is_symlink():
            raise ValueError("Vault directory cannot be a symlink.")
        self.meta_path = self.directory / "vault-meta.json"
        self.recovery_path = self.directory / "vault-recovery.json"
        self.index_path = self.directory / "vault-index.enc"
        self.records_dir = self.directory / "records"

    @classmethod
    def initialize(
        cls, directory: str | Path, password: str
    ) -> "DarmaPrivateVault":
        vault = cls(directory)
        if vault.directory.exists() and any(vault.directory.iterdir()):
            raise FileExistsError("Vault directory must be new or empty.")
        vault.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        vault.directory.chmod(0o700)
        vault.records_dir.mkdir(mode=0o700)
        salt = os.urandom(16)
        wrapping_key = _derive(password, salt)
        data_key = AESGCM.generate_key(bit_length=256)
        data_nonce = os.urandom(12)
        recovery_nonce = os.urandom(12)
        meta = {
            "vault_version": VAULT_VERSION,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "kdf": "scrypt",
            "kdf_n": 2**16,
            "kdf_r": 8,
            "kdf_p": 1,
            "salt_b64": base64.b64encode(salt).decode(),
            "wrapped_key_nonce_b64": base64.b64encode(data_nonce).decode(),
            "wrapped_key_b64": base64.b64encode(
                AESGCM(wrapping_key).encrypt(data_nonce, data_key, None)
            ).decode(),
            "collections": list(COLLECTIONS),
            "plaintext_content_at_rest": False,
            "rotation_generation": 0,
        }
        _secure_write(
            vault.meta_path,
            (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode(),
        )
        _secure_write(
            vault.recovery_path,
            (
                json.dumps(
                    {
                        "vault_version": VAULT_VERSION,
                        "salt_b64": base64.b64encode(salt).decode(),
                        "nonce_b64": base64.b64encode(recovery_nonce).decode(),
                        "encrypted_data_key_b64": base64.b64encode(
                            AESGCM(wrapping_key).encrypt(
                                recovery_nonce, data_key, None
                            )
                        ).decode(),
                        "warning": (
                            "Keep this recovery key separate from the vault. "
                            "It remains password-encrypted."
                        ),
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n"
            ).encode(),
        )
        vault._save_index(data_key, {"vault_version": VAULT_VERSION, "items": {}})
        return vault

    def unlock(self, password: str) -> bytes:
        if self.meta_path.is_symlink() or not self.meta_path.is_file():
            raise ValueError("Vault metadata is missing or is a symlink.")
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("Vault metadata is invalid.") from error
        try:
            salt = base64.b64decode(meta["salt_b64"], validate=True)
            nonce = base64.b64decode(meta["wrapped_key_nonce_b64"], validate=True)
            wrapped = base64.b64decode(meta["wrapped_key_b64"], validate=True)
            key = AESGCM(_derive(password, salt)).decrypt(nonce, wrapped, None)
        except (KeyError, ValueError, InvalidTag) as error:
            raise PermissionError("Vault password is invalid or vault is damaged.") from error
        self._load_index(key)
        return key

    def public_status(self) -> dict[str, object]:
        if self.directory.is_symlink():
            return {
                "initialized": False,
                "status": "BLOCKED_SYMLINK",
                "collections": list(COLLECTIONS),
            }
        if not self.meta_path.is_file():
            return {
                "initialized": False,
                "status": "NOT_INITIALIZED",
                "collections": list(COLLECTIONS),
            }
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return {
                "initialized": False,
                "status": "INVALID_METADATA",
                "collections": list(COLLECTIONS),
            }
        return {
            "initialized": True,
            "status": "ENCRYPTED_LOCKED",
            "collections": meta.get("collections", list(COLLECTIONS)),
            "rotation_generation": meta.get("rotation_generation"),
            "plaintext_content_at_rest": False,
            "recovery_file_present": (
                self.recovery_path.is_file() and not self.recovery_path.is_symlink()
            ),
        }

    def _load_index(self, key: bytes) -> dict[str, Any]:
        if self.index_path.is_symlink() or not self.index_path.is_file():
            raise ValueError("Vault index is missing or is a symlink.")
        raw = self.index_path.read_bytes()
        if len(raw) < 13:
            raise ValueError("Vault index is invalid.")
        try:
            index = json.loads(AESGCM(key).decrypt(raw[:12], raw[12:], None))
        except (InvalidTag, json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("Vault index authentication failed.") from error
        if (
            not isinstance(index, dict)
            or index.get("vault_version") != VAULT_VERSION
            or not isinstance(index.get("items"), dict)
        ):
            raise ValueError("Vault index schema is invalid.")
        return index

    def _save_index(self, key: bytes, index: dict[str, Any]) -> None:
        nonce = os.urandom(12)
        encrypted = nonce + AESGCM(key).encrypt(
            nonce,
            json.dumps(
                index, sort_keys=True, separators=(",", ":"), ensure_ascii=True
            ).encode(),
            None,
        )
        temporary = self.index_path.with_name(".vault-index.tmp")
        if self.index_path.exists() and self.index_path.is_symlink():
            raise ValueError("Vault index cannot be a symlink.")
        temporary.write_bytes(encrypted)
        temporary.chmod(0o600)
        os.replace(temporary, self.index_path)

    def put(
        self,
        password: str,
        collection: str,
        source: str | Path,
        *,
        item_id: str | None = None,
    ) -> dict[str, object]:
        if collection not in COLLECTIONS:
            raise ValueError("Vault collection is not recognized.")
        source_path = Path(source).expanduser()
        if source_path.is_symlink() or not source_path.is_file():
            raise ValueError("Vault source is missing or is a symlink.")
        plaintext = source_path.read_bytes()
        if not plaintext or len(plaintext) > MAX_ITEM_BYTES:
            raise ValueError("Vault item must contain 1–32 MiB.")
        identifier = item_id or hashlib.sha256(
            collection.encode() + b"\0" + plaintext
        ).hexdigest()
        if not isinstance(identifier, str) or len(identifier) not in range(16, 129):
            raise ValueError("Vault item identifier must be 16–128 characters.")
        key = self.unlock(password)
        index = self._load_index(key)
        record_id = hashlib.sha256(identifier.encode()).hexdigest()
        record_path = self.records_dir / f"{record_id}.enc"
        if record_id in index["items"] or record_path.exists():
            raise FileExistsError("Vault item identifier already exists.")
        nonce = os.urandom(12)
        associated = collection.encode("utf-8") + b":" + record_id.encode()
        encrypted = nonce + AESGCM(key).encrypt(nonce, plaintext, associated)
        _secure_write(record_path, encrypted)
        index["items"][record_id] = {
            "record_id": record_id,
            "collection": collection,
            "name": source_path.name,
            "identifier": identifier,
            "bytes": len(plaintext),
            "plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
            "stored_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        self._save_index(key, index)
        return {
            "item_id": record_id,
            "collection": collection,
            "bytes": len(plaintext),
            "plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
        }

    def get(
        self, password: str, record_id: str, destination: str | Path
    ) -> Path:
        if (
            not isinstance(record_id, str)
            or len(record_id) != 64
            or any(character not in "0123456789abcdef" for character in record_id)
        ):
            raise ValueError("Vault record identifier is invalid.")
        target = Path(destination).expanduser()
        if target.is_symlink() or target.exists():
            raise FileExistsError("Refusing to overwrite vault extraction output.")
        key = self.unlock(password)
        index = self._load_index(key)
        item = index["items"].get(record_id)
        record_path = self.records_dir / f"{record_id}.enc"
        if not isinstance(item, dict) or record_path.is_symlink() or not record_path.is_file():
            raise ValueError("Vault record is missing or damaged.")
        encrypted = record_path.read_bytes()
        associated = item["collection"].encode("utf-8") + b":" + record_id.encode()
        try:
            plaintext = AESGCM(key).decrypt(
                encrypted[:12], encrypted[12:], associated
            )
        except InvalidTag as error:
            raise ValueError("Vault record authentication failed.") from error
        if hashlib.sha256(plaintext).hexdigest() != item["plaintext_sha256"]:
            raise ValueError("Vault record digest failed.")
        _secure_write(target, plaintext)
        return target

    def inventory(self, password: str) -> dict[str, object]:
        key = self.unlock(password)
        items = list(self._load_index(key)["items"].values())
        return {
            "collections": {
                collection: sum(item.get("collection") == collection for item in items)
                for collection in COLLECTIONS
            },
            "item_count": len(items),
            "items": items,
            "plaintext_content_at_rest": False,
        }

    def rotate(self, password: str, new_password: str) -> Path:
        old_meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        generation = int(old_meta.get("rotation_generation", 0))
        archive = self.directory.parent / (
            f"{self.directory.name}.generation-{generation}"
        )
        if archive.exists() or archive.is_symlink():
            raise FileExistsError("A retained generation already exists.")
        shutil.copytree(self.directory, archive)
        try:
            data_key = self.unlock(password)
            self.meta_path.unlink()
            self.recovery_path.unlink()
            salt = os.urandom(16)
            wrapping_key = _derive(new_password, salt)
            nonce = os.urandom(12)
            recovery_nonce = os.urandom(12)
            meta = {
                **old_meta,
                "rotation_generation": generation + 1,
                "rotated_at_utc": datetime.now(timezone.utc).isoformat(),
                "salt_b64": base64.b64encode(salt).decode(),
                "wrapped_key_nonce_b64": base64.b64encode(nonce).decode(),
                "wrapped_key_b64": base64.b64encode(
                    AESGCM(wrapping_key).encrypt(nonce, data_key, None)
                ).decode(),
            }
            _secure_write(
                self.meta_path,
                (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode(),
            )
            _secure_write(
                self.recovery_path,
                (
                    json.dumps(
                        {
                            "vault_version": VAULT_VERSION,
                            "salt_b64": meta["salt_b64"],
                            "nonce_b64": base64.b64encode(recovery_nonce).decode(),
                            "encrypted_data_key_b64": base64.b64encode(
                                AESGCM(wrapping_key).encrypt(
                                    recovery_nonce, data_key, None
                                )
                            ).decode(),
                            "warning": "Separate password-encrypted recovery key.",
                        },
                        indent=2,
                        sort_keys=True,
                    )
                    + "\n"
                ).encode(),
            )
        except BaseException:
            shutil.rmtree(self.directory, ignore_errors=True)
            shutil.copytree(archive, self.directory)
            raise
        return archive


def _prompt_password(*, confirm: bool = False) -> str:
    password = getpass.getpass("Darma vault password: ")
    if confirm and password != getpass.getpass("Confirm password: "):
        raise ValueError("Passwords did not match.")
    return password


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Password-protected Darma vault.")
    parser.add_argument(
        "--vault", type=Path, default=default_vault_directory()
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("initialize")
    put = commands.add_parser("put")
    put.add_argument("--collection", choices=COLLECTIONS, required=True)
    put.add_argument("--source", type=Path, required=True)
    put.add_argument("--item-id")
    get = commands.add_parser("get")
    get.add_argument("--record-id", required=True)
    get.add_argument("--destination", type=Path, required=True)
    commands.add_parser("inventory")
    commands.add_parser("rotate")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "initialize":
            DarmaPrivateVault.initialize(args.vault, _prompt_password(confirm=True))
            result: object = {"initialized": str(args.vault)}
        elif args.command == "put":
            result = DarmaPrivateVault(args.vault).put(
                _prompt_password(),
                args.collection,
                args.source,
                item_id=args.item_id,
            )
        elif args.command == "get":
            result = {
                "extracted": str(
                    DarmaPrivateVault(args.vault).get(
                        _prompt_password(), args.record_id, args.destination
                    )
                )
            }
        elif args.command == "inventory":
            result = DarmaPrivateVault(args.vault).inventory(_prompt_password())
        else:
            result = {
                "retained_generation": str(
                    DarmaPrivateVault(args.vault).rotate(
                        _prompt_password(),
                        getpass.getpass("New Darma vault password: "),
                    )
                )
            }
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, PermissionError) as error:
        print(f"Darma vault operation failed: {error}", file=__import__("sys").stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
