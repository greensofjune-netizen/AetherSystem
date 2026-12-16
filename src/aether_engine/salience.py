"""Transparent, advisory salience scoring for incoming system signals."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_SALIENT_TERMS = {
    "critical_language": (
        "critical", "emergency", "urgent", "life-threatening",
        "safety risk", "immediate harm",
    ),
    "failure_language": (
        "failed", "failure", "error", "errors", "outage", "unavailable",
        "blocked", "degraded",
    ),
    "deadline_language": ("overdue", "deadline", "due today"),
}
_SIGNAL_SCORES = {
    "critical_language": 95,
    "failure_language": 80,
    "deadline_language": 65,
    "declared_priority_high": 80,
    "declared_priority_normal": 45,
    "declared_priority_low": 15,
}


def _contains_term(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def assess_salience(envelope: Mapping[str, Any]) -> dict[str, Any]:
    """Return an explainable priority hint without changing or dropping input."""
    payload = envelope.get("payload")
    payload = payload if isinstance(payload, Mapping) else {}
    text_parts = [str(envelope.get("event", "")), str(envelope.get("node", ""))]
    for key, value in payload.items():
        text_parts.append(str(key))
        if isinstance(value, (str, int, float, bool)):
            text_parts.append(str(value))
    searchable_text = " ".join(text_parts).casefold()

    signals = [
        signal
        for signal, terms in _SALIENT_TERMS.items()
        if any(_contains_term(searchable_text, term) for term in terms)
    ]
    priority = payload.get("priority")
    if isinstance(priority, str) and priority.casefold() in {"high", "normal", "low"}:
        signals.append(f"declared_priority_{priority.casefold()}")

    score = max((_SIGNAL_SCORES[signal] for signal in signals), default=20)
    level = "high" if score >= 75 else "normal" if score >= 40 else "low"
    return {
        "score": score,
        "level": level,
        "signals": signals,
        "recommended_action": (
            "human_review" if level == "high" else "monitor" if level == "normal" else "none"
        ),
        "method": "deterministic_keyword_rules_v1",
        "actions_taken": False,
    }