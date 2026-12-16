"""Advisory comparison of explicitly supplied semantic interpretations."""

from __future__ import annotations

from collections.abc import Mapping


def _text(value: object, field: str, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be non-empty text of at most {maximum} characters.")
    return value.strip()


def compare_interpretations(
    phrase: object,
    interpretations: object,
    *,
    context: object = None,
) -> dict[str, object]:
    """Compare supplied possibilities without deciding intent or executing actions."""
    phrase_text = _text(phrase, "phrase", 2000)
    context_text = None if context is None else _text(context, "context", 2000)
    if not isinstance(interpretations, list) or not 2 <= len(interpretations) <= 8:
        raise ValueError("Provide 2 to 8 possible interpretations.")

    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in interpretations:
        if not isinstance(candidate, Mapping) or set(candidate) != {"meaning", "implication"}:
            raise ValueError("Each interpretation must contain only meaning and implication.")
        meaning = _text(candidate["meaning"], "meaning", 500)
        implication = _text(candidate["implication"], "implication", 1000)
        key = " ".join(meaning.casefold().split())
        if key in seen:
            raise ValueError("Interpretations must be distinct.")
        seen.add(key)
        normalized.append({"meaning": meaning, "implication": implication})

    return {
        "protocol": "AETHER_SEMANTIC_COMPREHENSION_V1",
        "status": "CLARIFICATION_REQUIRED",
        "phrase": phrase_text,
        "context": context_text,
        "interpretations": normalized,
        "selected_interpretation": None,
        "counterfactuals": [
            {"if_interpretation": item["meaning"], "then_implication": item["implication"]}
            for item in normalized
        ],
        "implications_differ_textually": len({item["implication"] for item in normalized}) > 1,
        "clarifying_question": "Which interpretation did you intend, or did you mean something else?",
        "limitations": "Interpretations and implications are supplied by the caller, not independently inferred or verified. Hypotheticals do not establish causal effects or authorize actions.",
        "actions_executed": False,
        "independently_verified": False,
    }