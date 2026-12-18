"""Human review records for Darma and public-demonstration claims."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class HumanReviewRecord:
    reviewer: str
    reviewedUtc: str
    scope: str
    result: str
    limitations: tuple[str, ...]


def create_human_review_record(
    reviewer: str,
    scope: str,
    result: str,
    *,
    limitations: tuple[str, ...] = (),
) -> dict[str, object]:
    if not reviewer.strip():
        raise ValueError("Reviewer identity is required.")
    if not scope.strip():
        raise ValueError("Review scope is required.")
    if result not in {"approved", "rejected", "needs_revision"}:
        raise ValueError("Review result is not in the approval vocabulary.")
    record = HumanReviewRecord(reviewer.strip(), datetime.now(timezone.utc).isoformat(), scope.strip(), result, limitations)
    return {
        "reviewer": record.reviewer,
        "reviewedUtc": record.reviewedUtc,
        "scope": record.scope,
        "result": record.result,
        "limitations": list(record.limitations),
        "toolClaims": "No AI model claim or software test substitutes for this record.",
    }
