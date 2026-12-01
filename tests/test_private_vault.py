import json

import pytest

pytest.importorskip("cryptography.hazmat.primitives.ciphers.aead")

from aether_engine.private_vault import DarmaPrivateVault


def test_private_vault_round_trip_and_inventory(tmp_path):
    source = tmp_path / "document.txt"
    source.write_text("family archive content")
    vault = DarmaPrivateVault.initialize(tmp_path / "vault", "correct horse battery")
    report = vault.put(
        "correct horse battery", "family-personal", source
    )
    extracted = tmp_path / "extracted.txt"

    vault.get("correct horse battery", report["item_id"], extracted)
    inventory = vault.inventory("correct horse battery")

    assert extracted.read_text() == source.read_text()
    assert inventory["item_count"] == 1
    assert inventory["collections"]["family-personal"] == 1
    assert inventory["plaintext_content_at_rest"] is False
    assert source.read_bytes() not in (vault.directory / "vault-index.enc").read_bytes()
    assert report["item_id"] in str(inventory["items"][0])


def test_private_vault_rejects_wrong_password_and_tampering(tmp_path):
    source = tmp_path / "artifact.txt"
    source.write_text("important artifact")
    vault = DarmaPrivateVault.initialize(tmp_path / "vault", "password-one")
    record = vault.put("password-one", "important-documents", source)

    with pytest.raises(PermissionError, match="password is invalid"):
        vault.inventory("wrong-password")
    path = vault.records_dir / f"{record['item_id']}.enc"
    path.write_bytes(path.read_bytes()[:-1] + b"X")
    with pytest.raises(ValueError, match="authentication failed"):
        vault.get("password-one", record["item_id"], tmp_path / "out")


def test_private_vault_never_overwrites_output_or_item(tmp_path):
    source = tmp_path / "graph.txt"
    source.write_text("graph evidence")
    vault = DarmaPrivateVault.initialize(tmp_path / "vault", "password")
    report = vault.put("password", "telemetry-graphs", source, item_id="telemetry-graph-001")
    existing = tmp_path / "existing"
    existing.write_text("keep")

    with pytest.raises(FileExistsError, match="overwrite"):
        vault.get("password", report["item_id"], existing)
    with pytest.raises(FileExistsError, match="identifier"):
        vault.put(
            "password",
            "telemetry-graphs",
            source,
            item_id="telemetry-graph-001",
        )
    assert existing.read_text() == "keep"


def test_private_vault_rotation_retains_previous_generation(tmp_path):
    source = tmp_path / "transfer.txt"
    source.write_text("encrypted workload payload")
    vault = DarmaPrivateVault.initialize(tmp_path / "vault", "old-password")
    record = vault.put(
        "old-password", "workload-transfers", source
    )

    retained = vault.rotate("old-password", "new-password")

    assert retained.is_dir()
    assert vault.inventory("new-password")["item_count"] == 1
    with pytest.raises(PermissionError):
        vault.get("old-password", record["item_id"], tmp_path / "old-output")
    restored = vault.get("new-password", record["item_id"], tmp_path / "restored")
    assert restored.read_text() == "encrypted workload payload"


def test_vault_metadata_and_recovery_key_are_encrypted_wrappers(tmp_path):
    vault = DarmaPrivateVault.initialize(tmp_path / "vault", "secret-password")
    meta = json.loads(vault.meta_path.read_text())
    recovery = json.loads(vault.recovery_path.read_text())

    assert meta["plaintext_content_at_rest"] is False
    assert "secret-password" not in vault.meta_path.read_text()
    assert "wrapped_key_b64" in meta
    assert "encrypted_data_key_b64" in recovery
    assert "secret-password" not in vault.recovery_path.read_text()
    assert vault.public_status()["status"] == "ENCRYPTED_LOCKED"
    assert DarmaPrivateVault(tmp_path / "missing").public_status()["status"] == (
        "NOT_INITIALIZED"
    )
