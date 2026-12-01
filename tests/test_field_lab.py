import json

import pytest

from aether_engine.field_lab import FieldLabError, FieldLabJournal


def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "model.scad").write_text("cube([1,1,1]);")
    return root


def test_field_lab_links_observation_hypothesis_design_and_result(
    tmp_path,
):
    root = project(tmp_path)
    journal = FieldLabJournal(tmp_path / "field-lab.json")
    idea = journal.add(
        project_id="T-FARM-001",
        stage="idea",
        title="Soft-contact plant support",
        body="Can a hollow support improve repairability?",
        evidence_class="UNVERIFIED",
        next_question="Does the tie slot avoid concentrated stem pressure?",
        project_root=root,
    )
    design = journal.add(
        project_id="T-FARM-001",
        stage="design",
        title="Tie-slot model",
        body="A rounded slot preserves replaceable soft ties.",
        evidence_class="INFERRED",
        uncertainty="The field contact geometry is not tested.",
        parent_entry_id=idea["entry_id"],
        artifacts=[{"path": "model.scad", "role": "cad-source"}],
        project_root=root,
    )

    lineage = journal.lineage(design["entry_id"])
    brief = journal.daily_brief()

    assert [entry["stage"] for entry in lineage] == ["idea", "design"]
    assert lineage[-1]["artifacts"][0]["role"] == "cad-source"
    assert len(lineage[-1]["artifacts"][0]["sha256"]) == 64
    assert brief["question_count"] == 1
    assert "Can a hollow support" in json.dumps(journal.entries())
    assert "Uncertain" in brief["spoken_brief"]
    assert brief["action_execution"] == "BLOCKED"


def test_field_lab_allows_poetry_without_measuring_it(tmp_path):
    journal = FieldLabJournal(tmp_path / "field-lab.json")
    root = project(tmp_path)

    entry = journal.add(
        project_id="POETIC-001",
        stage="poetry",
        title="Rows as sentences",
        body="The field holds an open margin.",
        poetry="Rain writes in the grammar of leaves.",
        project_root=root,
    )

    assert entry["poetry_is_measurement"] is False
    assert entry["evidence_class"] == "UNVERIFIED"
    with pytest.raises(FieldLabError, match="not factual evidence"):
        journal.add(
            project_id="POETIC-001",
            stage="poetry",
            title="Measured poem",
            body="Not a measurement.",
            evidence_class="COMPLETED",
            project_root=root,
        )


def test_field_lab_rejects_private_material_and_action_commands(tmp_path):
    root = project(tmp_path)
    journal = FieldLabJournal(tmp_path / "field-lab.json")
    entry = journal.add(
        project_id="T-FARM-001",
        stage="idea",
        title="Safe idea",
        body="Explore a removable support attachment.",
        project_root=root,
    )

    with pytest.raises(FieldLabError, match="encrypted Darma vault"):
        journal.add(
            project_id="PRIVATE",
            stage="reflection",
            title="Private",
            body="family-personal password",
            project_root=root,
        )
    with pytest.raises(FieldLabError, match="human approval"):
        journal.promote_for_review(
            entry["entry_id"],
            action_requested="inspect printed geometry",
            human_approved=False,
        )
    with pytest.raises(FieldLabError, match="blocked"):
        journal.promote_for_review(
            entry["entry_id"],
            action_requested="start printer",
            human_approved=True,
        )


def test_field_lab_tamper_and_parent_integrity_are_verified(tmp_path):
    root = project(tmp_path)
    journal = FieldLabJournal(tmp_path / "field-lab.json")
    entry = journal.add(
        project_id="T-FARM-001",
        stage="observation",
        title="Indoor fit",
        body="The reference placeholder fit is pending.",
        project_root=root,
    )
    payload = json.loads(journal.path.read_text())
    payload["entries"][0]["title"] = "tampered"
    journal.path.write_text(json.dumps(payload))

    with pytest.raises(FieldLabError, match="integrity check failed"):
        journal.entries()
    with pytest.raises(FieldLabError, match="integrity check failed"):
        journal.lineage(entry["entry_id"])


def test_field_lab_private_artifact_paths_are_rejected(tmp_path):
    root = project(tmp_path)
    private = root / "family"
    private.mkdir()
    (private / "note.txt").write_text("private")
    journal = FieldLabJournal(tmp_path / "field-lab.json")

    with pytest.raises(FieldLabError, match="Private vault/family"):
        journal.add(
            project_id="T-FARM-001",
            stage="observation",
            title="Private reference",
            body="No private data should enter here.",
            artifacts=[{"path": "family/note.txt", "role": "source"}],
            project_root=root,
        )
