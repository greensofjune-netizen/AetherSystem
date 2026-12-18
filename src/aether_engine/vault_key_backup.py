"""Manage Jester vault keys in OS credential stores and encrypted backups."""

from __future__ import annotations

import argparse
import base64
import getpass
import json
import os
import secrets
import sys
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

_SERVICE_NAME = "AetherSystem JesterShieldVault"
_KEY_NAME = "AETHER_JESTER_VAULT_KEY"
_ACCESS_TOKEN_NAME = "AETHER_JESTER_VAULT_ACCESS_TOKEN"
_BACKUP_FORMAT = "aether-jester-vault-credentials-backup"
_BACKUP_VERSION = 2
_SCRYPT_N = 1 << 17
_SCRYPT_R = 8
_SCRYPT_P = 1
_SALT_SIZE = 16
_MAX_BACKUP_SIZE = 64 * 1024
_MIN_PASSPHRASE_LENGTH = 16


def _validate_passphrase(passphrase: str) -> None:
    if not isinstance(passphrase, str) or len(passphrase) < _MIN_PASSPHRASE_LENGTH:
        raise ValueError("passphrase must be at least 16 characters")


def _derive_backup_key(passphrase: str, salt: bytes) -> bytes:
    _validate_passphrase(passphrase)
    derived = Scrypt(
        salt=salt,
        length=32,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
    ).derive(passphrase.encode("utf-8"))
    return base64.urlsafe_b64encode(derived)


def _validate_access_token(access_token: str) -> None:
    if not isinstance(access_token, str) or not access_token or not access_token.isascii():
        raise ValueError("access token must be a non-empty ASCII string")


def encrypt_credentials_backup(
    vault_key: bytes,
    access_token: str,
    passphrase: str,
) -> bytes:
    """Encrypt the Fernet key and vault access token as one recovery bundle."""
    Fernet(vault_key)
    _validate_access_token(access_token)
    salt = os.urandom(_SALT_SIZE)
    credentials = json.dumps(
        {
            "encryption_key": vault_key.decode("ascii"),
            "access_token": access_token,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")
    token = Fernet(_derive_backup_key(passphrase, salt)).encrypt(credentials)
    document = {
        "format": _BACKUP_FORMAT,
        "version": _BACKUP_VERSION,
        "kdf": "scrypt",
        "kdf_parameters": {
            "n": _SCRYPT_N,
            "r": _SCRYPT_R,
            "p": _SCRYPT_P,
        },
        "salt": base64.urlsafe_b64encode(salt).decode("ascii"),
        "ciphertext": token.decode("ascii"),
    }
    return json.dumps(document, sort_keys=True, separators=(",", ":")).encode("ascii")


def decrypt_credentials_backup(backup: bytes, passphrase: str) -> tuple[bytes, str]:
    """Authenticate and decrypt a credential bundle, rejecting unknown formats."""
    _validate_passphrase(passphrase)
    if len(backup) > _MAX_BACKUP_SIZE:
        raise ValueError("backup file is too large")
    try:
        document = json.loads(backup)
        if (
            not isinstance(document, dict)
            or document.get("format") != _BACKUP_FORMAT
            or document.get("version") != _BACKUP_VERSION
            or document.get("kdf") != "scrypt"
            or document.get("kdf_parameters")
            != {"n": _SCRYPT_N, "r": _SCRYPT_R, "p": _SCRYPT_P}
        ):
            raise ValueError
        salt = base64.b64decode(document["salt"], altchars=b"-_", validate=True)
        token = document["ciphertext"].encode("ascii")
        if len(salt) != _SALT_SIZE:
            raise ValueError
        credentials = json.loads(
            Fernet(_derive_backup_key(passphrase, salt)).decrypt(token)
        )
        if not isinstance(credentials, dict) or set(credentials) != {
            "encryption_key",
            "access_token",
        }:
            raise ValueError
        vault_key = credentials["encryption_key"].encode("ascii")
        access_token = credentials["access_token"]
        Fernet(vault_key)
        _validate_access_token(access_token)
        return vault_key, access_token
    except (
        InvalidToken,
        KeyError,
        TypeError,
        UnicodeDecodeError,
        UnicodeEncodeError,
        ValueError,
    ) as error:
        raise ValueError(
            "backup is invalid, altered, or the passphrase is incorrect"
        ) from error


def write_backup_file(path: Path, backup: bytes) -> None:
    """Create a new backup file without overwriting an existing file."""
    if not path.parent.is_dir():
        raise FileNotFoundError(f"backup directory does not exist: {path.parent}")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as backup_file:
            backup_file.write(backup)
            backup_file.flush()
            os.fsync(backup_file.fileno())
    except Exception:
        path.unlink(missing_ok=True)
        raise


def read_backup_file(path: Path) -> bytes:
    if path.stat().st_size > _MAX_BACKUP_SIZE:
        raise ValueError("backup file is too large")
    return path.read_bytes()


def _get_secure_keyring() -> Any:
    try:
        import keyring
    except ImportError as error:
        raise RuntimeError(
            'Install the optional dependency with "pip install -e .[secure-vault]"'
        ) from error

    backend = keyring.get_keyring()
    supported_backends = {
        "win32": "keyring.backends.Windows",
        "darwin": "keyring.backends.macOS",
        "linux": "keyring.backends.SecretService",
    }
    expected_module = supported_backends.get(sys.platform)
    if (
        expected_module is None
        or type(backend).__module__ != expected_module
        or getattr(backend, "priority", 0) <= 0
    ):
        raise RuntimeError(
            "No supported OS credential store is available; refusing an insecure fallback"
        )
    return backend


def load_vault_credentials_from_keyring() -> tuple[bytes, str]:
    backend = _get_secure_keyring()
    encoded_key = backend.get_password(_SERVICE_NAME, _KEY_NAME)
    access_token = backend.get_password(_SERVICE_NAME, _ACCESS_TOKEN_NAME)
    if encoded_key is None or access_token is None:
        raise ValueError("Jester vault credentials are missing from the OS credential store")
    try:
        key = encoded_key.encode("ascii")
        Fernet(key)
        _validate_access_token(access_token)
    except (AttributeError, UnicodeEncodeError, ValueError) as error:
        raise ValueError("The stored Jester vault credentials are invalid") from error
    return key, access_token


def load_key_from_keyring() -> bytes:
    return load_vault_credentials_from_keyring()[0]


def load_access_token_from_keyring() -> str:
    return load_vault_credentials_from_keyring()[1]


def _store_credentials_in_backend(
    backend: Any,
    vault_key: bytes,
    access_token: str,
    replace: bool,
) -> None:
    Fernet(vault_key)
    _validate_access_token(access_token)
    names = (_KEY_NAME, _ACCESS_TOKEN_NAME)
    previous = {
        name: backend.get_password(_SERVICE_NAME, name)
        for name in names
    }
    if any(value is not None for value in previous.values()) and not replace:
        raise FileExistsError(
            "Jester vault credentials already exist; refusing to replace them"
        )
    values = (vault_key.decode("ascii"), access_token)
    try:
        for name, value in zip(names, values, strict=True):
            backend.set_password(_SERVICE_NAME, name, value)
    except Exception as error:
        try:
            for name, value in previous.items():
                if value is None:
                    if backend.get_password(_SERVICE_NAME, name) is not None:
                        backend.delete_password(_SERVICE_NAME, name)
                elif backend.get_password(_SERVICE_NAME, name) != value:
                    backend.set_password(_SERVICE_NAME, name, value)
        except Exception as rollback_error:
            raise RuntimeError(
                "Credential store update failed and rollback was incomplete"
            ) from rollback_error
        raise error


def initialize_key(backup_path: Path, passphrase: str) -> None:
    """Create credentials and an encrypted recovery backup before storing them."""
    backend = _get_secure_keyring()
    if any(
        backend.get_password(_SERVICE_NAME, name) is not None
        for name in (_KEY_NAME, _ACCESS_TOKEN_NAME)
    ):
        raise FileExistsError("Jester vault credentials already exist")
    vault_key = Fernet.generate_key()
    access_token = secrets.token_urlsafe(32)
    backup = encrypt_credentials_backup(vault_key, access_token, passphrase)
    write_backup_file(backup_path, backup)
    try:
        _store_credentials_in_backend(backend, vault_key, access_token, replace=False)
    except Exception as error:
        raise RuntimeError(
            "Encrypted backup was created, but credentials could not be stored; retain the backup"
        ) from error


def backup_existing_key(backup_path: Path, passphrase: str) -> None:
    vault_key, access_token = load_vault_credentials_from_keyring()
    backup = encrypt_credentials_backup(vault_key, access_token, passphrase)
    write_backup_file(backup_path, backup)


def restore_key(backup_path: Path, passphrase: str, replace: bool = False) -> None:
    vault_key, access_token = decrypt_credentials_backup(
        read_backup_file(backup_path), passphrase
    )
    backend = _get_secure_keyring()
    _store_credentials_in_backend(
        backend, vault_key, access_token, replace=replace
    )


def verify_backup(backup_path: Path, passphrase: str) -> bool:
    backup_key, backup_access_token = decrypt_credentials_backup(
        read_backup_file(backup_path), passphrase
    )
    stored_key, stored_access_token = load_vault_credentials_from_keyring()
    return secrets.compare_digest(backup_key, stored_key) and secrets.compare_digest(
        backup_access_token.encode("ascii"), stored_access_token.encode("ascii")
    )


def _prompt_passphrase(confirm: bool = False) -> str:
    passphrase = getpass.getpass("Backup passphrase: ")
    _validate_passphrase(passphrase)
    if confirm and passphrase != getpass.getpass("Confirm passphrase: "):
        raise ValueError("passphrases do not match")
    return passphrase


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aether-vault-key",
        description="Initialize, back up, restore, or verify the Jester vault key.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    initialize = commands.add_parser("init", help="create a key and encrypted backup")
    initialize.add_argument("--backup", type=Path, required=True)

    backup = commands.add_parser("backup", help="back up the key in the OS credential store")
    backup.add_argument("--output", type=Path, required=True)

    restore = commands.add_parser("restore", help="restore a key into the OS credential store")
    restore.add_argument("--backup", type=Path, required=True)
    restore.add_argument("--replace", action="store_true")

    verify = commands.add_parser("verify", help="compare a backup with the stored key")
    verify.add_argument("--backup", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "init":
            initialize_key(args.backup, _prompt_passphrase(confirm=True))
            print(
                "Vault encryption key and access token stored in OS credential store; "
                f"encrypted backup created: {args.backup}"
            )
        elif args.command == "backup":
            backup_existing_key(args.output, _prompt_passphrase(confirm=True))
            print(f"Encrypted credentials backup created: {args.output}")
        elif args.command == "restore":
            restore_key(args.backup, _prompt_passphrase(), replace=args.replace)
            print("Vault encryption key and access token restored to OS credential store")
        elif args.command == "verify":
            if not verify_backup(args.backup, _prompt_passphrase()):
                print("Backup does not match the stored vault credentials", file=sys.stderr)
                return 1
            print("Backup decrypts and matches the stored vault credentials")
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())