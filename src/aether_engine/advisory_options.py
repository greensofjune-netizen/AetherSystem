"""Shared, advisory ranking of user and agent-proposed options.

Every proposal remains visible, including unverified or low-scoring ones. Scores
are deterministic calculations over submitted assessments, not independent
verification, objective truth, or authority to act.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

MAX_OPTIONS = 100
MAX_TEXT_LENGTH = 2_000
_ALLOWED_SOURCES = frozenset({"USER", "DARMA", "ROUND_TABLE"})
_ALLOWED_EVIDENCE_STATUSES = frozenset(
    {"VERIFIED", "PARTIAL", "UNVERIFIED", "NOT_APPLICABLE"}
)
_WEIGHTS = {
    "scope_fit": Decimal("0.20"),
    "evidence_strength": Decimal("0.25"),
    "expected_benefit": Decimal("0.20"),
    "feasibility": Decimal("0.15"),
    "reversibility": Decimal("0.10"),
    "risk": Decimal("0.10"),
}
_SCORE_FIELDS = frozenset(_WEIGHTS)


def _text(value: object, field: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or len(value) > MAX_TEXT_LENGTH:
        raise ValueError(f"{field} must be text of at most {MAX_TEXT_LENGTH} characters.")
    if not allow_empty and not value.strip():
        raise ValueError(f"{field} must be non-empty text.")
    return value.strip()


def _score(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError(f"{field} must be a finite score from 0 to 5.")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f"{field} must be a finite score from 0 to 5.") from error
    if not result.is_finite() or not Decimal("0") <= result <= Decimal("5"):
        raise ValueError(f"{field} must be a finite score from 0 to 5.")
    return result


def _normalize_option(option: object) -> dict[str, Any]:
    if not isinstance(option, Mapping):
        raise ValueError("Every option must be an object.")
    allowed_fields = {
        "option_id",
        "source",
        "contributor",
        "title",
        "description",
        "expected_impact",
        "risk_note",
        "evidence_note",
        "evidence_status",
        "assumptions",
        "scores",
    }
    if set(option) != allowed_fields:
        raise ValueError("Every option must contain exactly the supported fields.")

    source = _text(option["source"], "source").upper()
    if source not in _ALLOWED_SOURCES:
        raise ValueError("source must be USER, DARMA, or ROUND_TABLE.")
    evidence_status = _text(option["evidence_status"], "evidence_status").upper()
    if evidence_status not in _ALLOWED_EVIDENCE_STATUSES:
        raise ValueError("evidence_status is not a supported status.")

    assumptions = option["assumptions"]
    if (
        not isinstance(assumptions, list)
        or len(assumptions) > 20
        or any(not isinstance(item, str) or not item.strip() for item in assumptions)
    ):
        raise ValueError("assumptions must be a list of up to 20 non-empty strings.")

    scores = option["scores"]
    if not isinstance(scores, Mapping) or set(scores) != _SCORE_FIELDS:
        raise ValueError(f"scores must contain exactly: {', '.join(sorted(_SCORE_FIELDS))}.")
    normalized_scores = {
        field: _score(scores[field], field) for field in sorted(_SCORE_FIELDS)
    }

    return {
        "option_id": _text(option["option_id"], "option_id", allow_empty=False),
        "source": source,
        "contributor": _text(option["contributor"], "contributor"),
        "title": _text(option["title"], "title"),
        "description": _text(option["description"], "description"),
        "expected_impact": _text(option["expected_impact"], "expected_impact"),
        "risk_note": _text(option["risk_note"], "risk_note"),
        "evidence_note": _text(option["evidence_note"], "evidence_note"),
        "evidence_status": evidence_status,
        "assumptions": [_text(item, "assumption") for item in assumptions],
        "scores": normalized_scores,
    }


def _ranked_score(scores: Mapping[str, Decimal]) -> Decimal:
    weighted_total = sum(
        (
            (Decimal("5") - value if criterion == "risk" else value)
            * _WEIGHTS[criterion]
            for criterion, value in scores.items()
        ),
        start=Decimal("0"),
    )
    return (weighted_total / Decimal("5") * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def rank_advisory_options(options: object) -> dict[str, Any]:
    """Score all submitted candidates and return the highest two for review.

    The source of a proposal does not affect its score. The top two are a
    provisional shortlist only; they are not approvals or objective judgments.
    """
    if not isinstance(options, list) or len(options) > MAX_OPTIONS:
        raise ValueError(f"options must be a list of at most {MAX_OPTIONS} entries.")

    normalized = [_normalize_option(option) for option in options]
    identifiers = [option["option_id"] for option in normalized]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("option_id values must be unique.")

    ranked = []
    for option in normalized:
        score = _ranked_score(option["scores"])
        ranked.append(
            {
                **option,
                "calculated_score_percent": str(score),
                "rank_status": "PROVISIONAL_REVIEW_PRIORITY",
                "human_review_required": True,
            }
        )
    ranked.sort(
        key=lambda item: (-Decimal(item["calculated_score_percent"]), item["option_id"])
    )

    if len(ranked) >= 2:
        selection_status = "TOP_TWO_SHORTLISTED_FOR_HUMAN_REVIEW"
    elif ranked:
        selection_status = "ONE_CANDIDATE_ONLY_NO_SECOND_OPTION_INVENTED"
    else:
        selection_status = "NO_CANDIDATES_SUBMITTED"

    return {
        "protocol": "AETHER_ADVISORY_OPTIONS_V1",
        "selection_status": selection_status,
        "recommended_options": ranked[:2],
        "all_candidates_preserved": ranked,
        "candidate_count": len(ranked),
        "scoring_method": {
            "scale": "Each submitted assessment ranges from 0 (low) to 5 (high).",
            "risk_treatment": "Risk is reversed; lower submitted risk scores rank better.",
            "weights": {key: str(value) for key, value in _WEIGHTS.items()},
            "source_neutral": True,
            "assessments_independently_verified": False,
            "weights_status": "PROVISIONAL_REFERENCE_ONLY_NOT_APPROVED",
        },
        "actions_executed": False,
        "approval_granted": False,
        "notice": (
            "Scores are transparent calculations over submitted assessments, not "
            "verified facts or objective truth. Review evidence, uncertainty, impacts, "
            "and assumptions before choosing; no option is executed automatically."
        ),
    }