"""Plan source-grounded, modernly annotated historical lessons.

Original source records and modern amendments are separate immutable records.
This module plans review tasks only; it does not interpret history, alter source
texts, or claim comprehensive coverage of ancient civilizations.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

from .sequence_protocol import plan_task_sequence

MAX_SOURCE_TEXT_CHARACTERS = 1_000_000
MAX_HISTORICAL_SOURCES = 50
MAX_MODERN_AMENDMENTS = 100


def _required_text(value: object, field_name: str, maximum: int = 2_000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field_name} must be non-empty text of at most {maximum} characters.")
    return value


@dataclass(frozen=True, slots=True)
class HistoricalSourceSnapshot:
    """An exact, immutable source excerpt with provenance and an integrity hash."""

    source_id: str
    title: str
    creator: str
    publisher: str
    source_url: str
    language: str
    edition_or_translation: str
    text_scope: str
    original_text: str
    original_text_sha256: str = field(init=False)

    def __post_init__(self) -> None:
        for field_name in (
            "source_id",
            "title",
            "creator",
            "publisher",
            "source_url",
            "language",
            "edition_or_translation",
            "text_scope",
        ):
            _required_text(getattr(self, field_name), field_name)
        if not isinstance(self.original_text, str) or not self.original_text:
            raise ValueError("original_text must be a non-empty string.")
        if len(self.original_text) > MAX_SOURCE_TEXT_CHARACTERS:
            raise ValueError(
                f"original_text cannot exceed {MAX_SOURCE_TEXT_CHARACTERS} characters."
            )
        digest = hashlib.sha256(self.original_text.encode("utf-8")).hexdigest()
        object.__setattr__(self, "original_text_sha256", digest)


@dataclass(frozen=True, slots=True)
class ModernAmendment:
    """A present-day analysis kept distinct from the historical source."""

    amendment_id: str
    title: str
    analysis: str
    references: tuple[str, ...]

    def __post_init__(self) -> None:
        for field_name in ("amendment_id", "title", "analysis"):
            _required_text(getattr(self, field_name), field_name)
        if (
            not isinstance(self.references, tuple)
            or not self.references
            or any(not isinstance(item, str) or not item.strip() for item in self.references)
        ):
            raise ValueError("references must be a non-empty tuple of source references.")


def plan_historical_lesson(
    civilization: str,
    sources: Sequence[HistoricalSourceSnapshot],
    modern_amendments: Sequence[ModernAmendment] = (),
) -> dict[str, Any]:
    """Build an evidence-first lesson plan without changing or interpreting sources."""
    civilization_name = _required_text(civilization, "civilization", 200)
    if (
        not isinstance(sources, Sequence)
        or isinstance(sources, (str, bytes))
        or not 1 <= len(sources) <= MAX_HISTORICAL_SOURCES
    ):
        raise ValueError(f"sources must contain 1 to {MAX_HISTORICAL_SOURCES} source records.")
    if any(not isinstance(source, HistoricalSourceSnapshot) for source in sources):
        raise TypeError("Every source must be a HistoricalSourceSnapshot.")
    source_ids = [source.source_id for source in sources]
    if len(set(source_ids)) != len(source_ids):
        raise ValueError("Source ids must be unique within a lesson.")

    if (
        not isinstance(modern_amendments, Sequence)
        or isinstance(modern_amendments, (str, bytes))
        or len(modern_amendments) > MAX_MODERN_AMENDMENTS
    ):
        raise ValueError(
            f"modern_amendments must contain at most {MAX_MODERN_AMENDMENTS} records."
        )
    if any(not isinstance(item, ModernAmendment) for item in modern_amendments):
        raise TypeError("Every amendment must be a ModernAmendment.")
    amendment_ids = [item.amendment_id for item in modern_amendments]
    if len(set(amendment_ids)) != len(amendment_ids):
        raise ValueError("Amendment ids must be unique within a lesson.")

    tasks = [
        {
            "id": "verify-provenance",
            "title": "Verify source provenance and preserve original text",
            "depends_on": [],
            "acceptance": (
                "Each source has provenance and its original text matches its recorded SHA-256."
            ),
            "required_inputs": ["source metadata", "original source text", "integrity digest"],
            "assumptions": ["A hash detects byte changes but does not prove authenticity."],
            "verification_method": "Recompute SHA-256 over the exact UTF-8 source text.",
        },
        {
            "id": "establish-context",
            "title": "Establish historical context and uncertainty",
            "depends_on": ["verify-provenance"],
            "acceptance": (
                "Period, place, genre, authorship or attribution, transmission, and uncertainty are sourced."
            ),
            "required_inputs": ["claim-level historical references", "context notes"],
            "assumptions": ["Dates and attributions may be contested or approximate."],
            "verification_method": "Review each factual claim against its cited reference.",
        },
        {
            "id": "map-perspectives",
            "title": "Map benefits, harms, and affected perspectives",
            "depends_on": ["establish-context"],
            "acceptance": (
                "The account distinguishes groups, interests, and evidence without flattening them into a single verdict."
            ),
            "required_inputs": ["source-grounded claims", "affected groups", "counterevidence"],
            "assumptions": ["Surviving sources may privilege particular groups or institutions."],
            "verification_method": "Check that benefits, harms, and evidence gaps are separately recorded.",
        },
        {
            "id": "separate-modern-analysis",
            "title": "Keep modern amendments separate from historical material",
            "depends_on": ["establish-context"],
            "acceptance": (
                "Every modern interpretation is labeled, dated, and referenced outside the original source record."
            ),
            "required_inputs": ["modern amendment records", "current references"],
            "assumptions": ["Modern concepts must not be attributed to historical authors without evidence."],
            "verification_method": "Inspect output boundaries and verify amendment references.",
        },
        {
            "id": "synthesize-lessons",
            "title": "Synthesize lessons and limits",
            "depends_on": ["map-perspectives", "separate-modern-analysis"],
            "acceptance": (
                "Lessons identify what is supported, what is debated, and what cannot be inferred."
            ),
            "required_inputs": ["verified context", "perspective map", "separate modern analysis"],
            "assumptions": ["A lesson is an interpretation, not a timeless rule or instruction."],
            "verification_method": "Independent reviewer checks conclusions against cited evidence.",
        },
    ]
    plan = plan_task_sequence(tasks)
    behavior_events = [
        "historical.lesson.plan_created",
        "historical.source.provenance_reviewed",
        "historical.source.integrity_checked",
        "historical.context.uncertainty_recorded",
        "historical.perspectives.impacts_mapped",
        "historical.modern_analysis.separated",
        "historical.lesson.synthesis_reviewed",
    ]

    return {
        "protocol": "AETHER_HISTORICAL_LESSON_V1",
        "civilization": civilization_name,
        "status": "PLANNED_NOT_REVIEWED",
        "coverage_status": "PARTIAL_CASE_STUDY_NOT_COMPREHENSIVE",
        "source_snapshots": [asdict(source) for source in sources],
        "modern_amendments": [
            {
                **asdict(amendment),
                "record_type": "MODERN_ANALYSIS_NOT_ORIGINAL_SOURCE",
            }
            for amendment in modern_amendments
        ],
        "task_plan": plan,
        "behavior_events": [
            {"event": event, "status": "EXPECTED_NOT_OBSERVED"}
            for event in behavior_events
        ],
        "original_source_altered": False,
        "actions_executed": False,
        "historical_claims_generated": False,
        "independent_review_completed": False,
    }