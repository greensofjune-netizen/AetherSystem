import hashlib

import pytest

from aether_engine.historical_lesson_protocol import (
    HistoricalSourceSnapshot,
    ModernAmendment,
    plan_historical_lesson,
)


def _source(text="Original text, with its exact spacing.\n"):
    return HistoricalSourceSnapshot(
        source_id="hammurabi-source-1",
        title="Example primary source record",
        creator="Unknown",
        publisher="Example archive",
        source_url="https://example.org/source",
        language="English translation",
        edition_or_translation="Example edition",
        text_scope="Short excerpt supplied for protocol testing",
        original_text=text,
    )


def test_original_source_is_preserved_and_hashed_separately_from_amendment():
    original_text = "Original text, with its exact spacing.\n"
    amendment = ModernAmendment(
        amendment_id="modern-review-1",
        title="Present-day comparison",
        analysis="Compare this source with a clearly named modern standard.",
        references=("https://example.org/modern-reference",),
    )

    plan = plan_historical_lesson("Hammurabi", [_source(original_text)], [amendment])

    assert plan["source_snapshots"][0]["original_text"] == original_text
    assert plan["source_snapshots"][0]["original_text_sha256"] == hashlib.sha256(
        original_text.encode("utf-8")
    ).hexdigest()
    assert plan["modern_amendments"][0]["record_type"] == (
        "MODERN_ANALYSIS_NOT_ORIGINAL_SOURCE"
    )
    assert plan["original_source_altered"] is False
    assert plan["historical_claims_generated"] is False


def test_plan_has_ordered_context_perspective_and_modern_review_tasks():
    plan = plan_historical_lesson("Hammurabi", [_source()])

    steps = plan["task_plan"]["steps"]
    assert [step["id"] for step in steps] == [
        "verify-provenance",
        "establish-context",
        "map-perspectives",
        "separate-modern-analysis",
        "synthesize-lessons",
    ]
    assert plan["task_plan"]["actions_executed"] is False
    assert all(
        event["status"] == "EXPECTED_NOT_OBSERVED"
        for event in plan["behavior_events"]
    )
    assert plan["coverage_status"] == "PARTIAL_CASE_STUDY_NOT_COMPREHENSIVE"


def test_snapshot_is_immutable_and_duplicate_source_ids_are_rejected():
    source = _source()
    with pytest.raises(AttributeError):
        source.title = "Altered"

    with pytest.raises(ValueError, match="unique"):
        plan_historical_lesson("Hammurabi", [source, source])


def test_modern_amendment_requires_references():
    with pytest.raises(ValueError, match="references"):
        ModernAmendment(
            amendment_id="review-1",
            title="Modern review",
            analysis="A present-day comparison.",
            references=(),
        )