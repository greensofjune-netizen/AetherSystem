import json
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

pytest.importorskip("cryptography.fernet")

from aether_engine.darma_handoff import (
    create_handoff,
    merge_handoff,
    read_handoff,
    transfer_handoff,
)
from aether_engine.database import AetherStore


def seed_store(path: Path) -> AetherStore:
    store = AetherStore(path)
    store.add_task("Poetry and code", "Build the evidence path.", priority="high")
    store.add_event("darma", "Read-only workflow verified.")
    return store


def test_handoff_round_trip_merges_without_overwriting(tmp_path):
    source = seed_store(tmp_path / "source.sqlite3")
    target = AetherStore(tmp_path / "target.sqlite3")
    handoff = tmp_path / "archimedes.darma-handoff.json"
    key_file = tmp_path / "archimedes.darma-key"

    report = create_handoff(source, handoff, key_file)
    payload = read_handoff(handoff, key_file)
    merged = merge_handoff(target, handoff, key_file)

    assert report["task_count"] == 1
    assert report["event_count"] == 1
    assert payload["tasks"][0]["title"] == "Poetry and code"
    assert merged == {"tasks_added": 1, "events_added": 1, "conflicts": 0}
    assert target.export_data() == source.export_data()
    assert "Poetry and code" not in handoff.read_text()
    assert handoff.stat().st_mode & 0o077 == 0
    assert key_file.stat().st_mode & 0o077 == 0


def test_handoff_rejects_wrong_key_without_changing_target(tmp_path):
    source = seed_store(tmp_path / "source.sqlite3")
    handoff = tmp_path / "handoff.json"
    key_file = tmp_path / "key"
    create_handoff(source, handoff, key_file)
    wrong_handoff = tmp_path / "wrong-handoff"
    wrong_key = tmp_path / "wrong-key"
    create_handoff(AetherStore(tmp_path / "empty.sqlite3"), wrong_handoff, wrong_key)
    target = AetherStore(tmp_path / "target.sqlite3")
    target.add_task("Keep me")
    before = target.export_data()

    with pytest.raises(ValueError, match="invalid or does not match"):
        merge_handoff(target, handoff, wrong_key)

    assert target.export_data() == before


def test_handoff_conflicts_preserve_both_original_databases(tmp_path):
    source = AetherStore(tmp_path / "source.sqlite3")
    source.add_task("Laptop version")
    target = AetherStore(tmp_path / "target.sqlite3")
    target.add_task("Archimedes version")
    target_before = target.export_data()
    source_before = source.export_data()
    handoff = tmp_path / "handoff.json"
    key_file = tmp_path / "key"
    create_handoff(source, handoff, key_file)

    with pytest.raises(ValueError, match="no data was changed"):
        merge_handoff(target, handoff, key_file)

    assert source.export_data() == source_before
    assert target.export_data() == target_before


def test_handoff_detects_tampering_before_decryption(tmp_path):
    source = seed_store(tmp_path / "source.sqlite3")
    handoff = tmp_path / "handoff.json"
    key_file = tmp_path / "key"
    create_handoff(source, handoff, key_file)
    envelope = json.loads(handoff.read_text())
    envelope["payload"] = envelope["payload"][:-2] + "AA"
    handoff.write_text(json.dumps(envelope))

    with pytest.raises(ValueError, match="integrity check failed"):
        read_handoff(handoff, key_file)


def test_handoff_never_overwrites_files(tmp_path):
    source = seed_store(tmp_path / "source.sqlite3")
    handoff = tmp_path / "handoff.json"
    key_file = tmp_path / "key"
    handoff.write_text("existing")
    key_file.write_bytes(b"existing")

    with pytest.raises(FileExistsError, match="overwrite"):
        create_handoff(source, handoff, key_file)

    assert handoff.read_text() == "existing"
    assert key_file.read_bytes() == b"existing"


def test_scp_transfers_only_ciphertext_not_key_file(tmp_path):
    handoff = tmp_path / "handoff.json"
    handoff.write_text("{}")
    key_file = tmp_path / "key"
    key_file.write_text("secret")
    runner = Mock(
        return_value=subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
    )

    transfer_handoff(handoff, destination="archimedes:/safe/inbox", runner=runner)

    command = runner.call_args.args[0]
    assert str(handoff) in command
    assert str(key_file) not in command
    assert command[-1] == "archimedes:/safe/inbox"
