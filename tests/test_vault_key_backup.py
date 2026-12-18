import json

import pytest

pytest.importorskip("cryptography.fernet")

from cryptography.fernet import Fernet

import aether_engine.vault_key_backup as vault_backup
from aether_engine.secure_vault import JesterShieldVault


class MemoryKeyring:
    def __init__(self):
        self.values = {}

    def get_password(self, service, username):
        return self.values.get((service, username))

    def set_password(self, service, username, value):
        self.values[(service, username)] = value

    def delete_password(self, service, username):
        del self.values[(service, username)]


PASSPHRASE = "correct horse battery staple"


def test_encrypted_backup_round_trip_and_wrong_passphrase_rejected():
    key = Fernet.generate_key()
    access_token = "generated-access-token-for-test"

    backup = vault_backup.encrypt_credentials_backup(key, access_token, PASSPHRASE)

    assert key not in backup
    assert access_token.encode("ascii") not in backup
    assert vault_backup.decrypt_credentials_backup(backup, PASSPHRASE) == (
        key,
        access_token,
    )
    with pytest.raises(ValueError, match="passphrase is incorrect"):
        vault_backup.decrypt_credentials_backup(backup, "a different long passphrase")


def test_backup_rejects_tampering_and_unsupported_kdf_costs():
    key = Fernet.generate_key()
    access_token = "generated-access-token-for-test"
    document = json.loads(
        vault_backup.encrypt_credentials_backup(key, access_token, PASSPHRASE)
    )
    document["ciphertext"] = document["ciphertext"][:-2] + "AA"

    with pytest.raises(ValueError, match="invalid, altered"):
        vault_backup.decrypt_credentials_backup(json.dumps(document).encode(), PASSPHRASE)

    document = json.loads(
        vault_backup.encrypt_credentials_backup(key, access_token, PASSPHRASE)
    )
    document["kdf_parameters"]["n"] *= 2
    with pytest.raises(ValueError, match="invalid, altered"):
        vault_backup.decrypt_credentials_backup(json.dumps(document).encode(), PASSPHRASE)


def test_backup_file_is_created_exclusively(tmp_path):
    path = tmp_path / "vault-key.backup"
    vault_backup.write_backup_file(path, b"encrypted backup")

    with pytest.raises(FileExistsError):
        vault_backup.write_backup_file(path, b"replacement")

    assert path.read_bytes() == b"encrypted backup"


def test_initialize_backup_restore_and_vault_recovery(tmp_path, monkeypatch):
    keyring = MemoryKeyring()
    monkeypatch.setattr(vault_backup, "_get_secure_keyring", lambda: keyring)
    backup_path = tmp_path / "jester-key.backup"

    vault_backup.initialize_key(backup_path, PASSPHRASE)
    stored_key, stored_access_token = vault_backup.load_vault_credentials_from_keyring()
    assert stored_access_token
    assert vault_backup.verify_backup(backup_path, PASSPHRASE)
    with pytest.raises(FileExistsError, match="credentials already exist"):
        vault_backup.initialize_key(tmp_path / "second.backup", PASSPHRASE)

    keyring.values.clear()
    vault_backup.restore_key(backup_path, PASSPHRASE)

    restored_vault = JesterShieldVault.from_keyring()
    encrypted = JesterShieldVault(
        stored_access_token, encryption_key=stored_key
    ).secure_data("restored payload")
    assert restored_vault.access_vault(encrypted, stored_access_token) == "restored payload"


def test_restore_refuses_replacement_without_explicit_approval(tmp_path, monkeypatch):
    keyring = MemoryKeyring()
    monkeypatch.setattr(vault_backup, "_get_secure_keyring", lambda: keyring)
    backup_path = tmp_path / "jester-key.backup"
    vault_backup.initialize_key(backup_path, PASSPHRASE)
    keyring.values.clear()
    keyring.set_password(
        vault_backup._SERVICE_NAME,
        vault_backup._KEY_NAME,
        Fernet.generate_key().decode("ascii"),
    )

    with pytest.raises(FileExistsError, match="refusing to replace"):
        vault_backup.restore_key(backup_path, PASSPHRASE)


def test_partial_credential_store_write_is_rolled_back():
    class FailingKeyring(MemoryKeyring):
        def set_password(self, service, username, value):
            if username == vault_backup._ACCESS_TOKEN_NAME:
                raise RuntimeError("credential store unavailable")
            super().set_password(service, username, value)

    keyring = FailingKeyring()
    with pytest.raises(RuntimeError, match="credential store unavailable"):
        vault_backup._store_credentials_in_backend(
            keyring,
            Fernet.generate_key(),
            "generated-access-token-for-test",
            replace=False,
        )

    assert keyring.values == {}