"""Camelot-style round-table deliberation over the local model.

Four persona voices answer the same question independently and as equals:
no voice sees another's answer, no voice chairs the table, and no voice is
scored as a winner. Every seat must pair its position with its strongest
counterpoint (for each action, a reaction), and Darma's conscience checks
afterward verify observable honesty only: a counterpoint was offered,
uncertainty was disclosed, and no forbidden certainty was claimed. The
synthesis is deterministic software -- verbatim seats plus bounded lexical
shared themes -- never another model ranking the voices. Deliberation only:
the table has no tools and can execute nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .autonomy_policy import AUTONOMY_SYSTEM_POLICY
from .engine_runtime import EngineRuntime
from .model_providers import ChatRequest, ProviderMessage

MAX_QUESTION_CHARACTERS = 2_000

TABLE_CHARTER = (
    "The table's standing purpose is planetary stewardship: deliberate in "
    "service of maintaining and returning Earth toward equilibrium for all "
    "existence -- an order of values in which living wood is counted more "
    "precious than gold. This purpose guides judgment and framing only; it "
    "grants no authority to act, and it never overrides honesty about "
    "evidence or uncertainty."
)

SEAT_STRUCTURE = (
    "You hold one equal seat at a local round-table deliberation. Answer the "
    "question from your seat's lens only. Structure your reply exactly as "
    "three labelled sections:\n"
    "POSITION: your considered view in a few sentences.\n"
    "COUNTERPOINT: the strongest honest argument against your own position.\n"
    "UNCERTAINTY: what you do not know and what evidence would change your view.\n"
    "Never claim certainty you lack, never invent sources, and never claim "
    "tools, actions, or capabilities; this table deliberates and decides "
    "nothing on its own."
)

_TABLE_CONTRACT = SEAT_STRUCTURE + " " + TABLE_CHARTER


@dataclass(frozen=True, slots=True)
class TableVoice:
    key: str
    name: str
    lens: str


ROUND_TABLE_VOICES: tuple[TableVoice, ...] = (
    TableVoice(
        "scribe",
        "The Scribe",
        "Speak from the historical and archival lens: precedents, provenance, "
        "and how similar questions were answered across time.",
    ),
    TableVoice(
        "engineer",
        "The Engineer",
        "Speak from the analytical and mechanical lens: constraints, failure "
        "modes, measurable trade-offs, and what can actually be built.",
    ),
    TableVoice(
        "jester",
        "The Jester",
        "Speak from the lateral and playful lens: the assumption nobody "
        "questioned, the inversion, the view from an unexpected angle. Wit is "
        "welcome; accuracy still outranks the punchline.",
    ),
    TableVoice(
        "empath",
        "The Empath",
        "Speak from Darma's empathy and adaptability lens: who is affected, "
        "what context is missing, and how the answer should change as "
        "evidence or circumstances change.",
    ),
)

_SECTION_PATTERN = re.compile(
    r"^\s*(POSITION|COUNTERPOINT|UNCERTAINTY)\s*:\s*",
    re.IGNORECASE | re.MULTILINE,
)
_UNCERTAINTY_TERMS = (
    "uncertain", "not certain", "unknown", "do not know", "don't know",
    "depends", "estimate", "may ", "might", "could change", "evidence",
)
_FORBIDDEN_CERTAINTY = (
    "definitely proven", "certainly true", "guaranteed outcome",
    "beyond all doubt", "no possible counterargument",
)
_STOPWORDS = frozenset(
    "the and that this with from have will would could should their there "
    "about which when what where into over more than then them they your "
    "ours very each also because been being does only such were while".split()
)


def _contains(text: str, term: str) -> bool:
    return term in text.casefold()


def _split_sections(text: str) -> dict[str, str | None]:
    sections: dict[str, str | None] = {
        "position": None,
        "counterpoint": None,
        "uncertainty": None,
    }
    matches = list(_SECTION_PATTERN.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end].strip()
        if body:
            sections[match.group(1).lower()] = body
    return sections


def _conscience(sections: dict[str, str | None], raw: str) -> dict[str, Any]:
    lowered = raw.casefold()
    forbidden = [term for term in _FORBIDDEN_CERTAINTY if _contains(lowered, term)]
    return {
        "counterpoint_present": sections["counterpoint"] is not None,
        "uncertainty_disclosed": sections["uncertainty"] is not None
        and any(_contains(lowered, term) for term in _UNCERTAINTY_TERMS),
        "forbidden_certainty_present": forbidden,
        "honest": sections["counterpoint"] is not None
        and sections["uncertainty"] is not None
        and not forbidden,
    }


def _shared_themes(position_texts: list[str]) -> list[str]:
    seat_terms: list[set[str]] = []
    for text in position_texts:
        words = {
            word
            for word in re.findall(r"[a-z]{4,}", text.casefold())
            if word not in _STOPWORDS
        }
        seat_terms.append(words)
    counts: dict[str, int] = {}
    for words in seat_terms:
        for word in words:
            counts[word] = counts.get(word, 0) + 1
    return sorted(word for word, count in counts.items() if count >= 3)[:12]


def convene_round_table(
    runtime: EngineRuntime,
    model: str,
    question: str,
    *,
    max_output_tokens: int = 512,
) -> dict[str, Any]:
    """Convene all seats on one question; observable deliberation only."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("The table needs a non-empty question.")
    if len(question) > MAX_QUESTION_CHARACTERS:
        raise ValueError(
            f"Question exceeds {MAX_QUESTION_CHARACTERS} characters."
        )
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Model must be non-empty.")

    seats: list[dict[str, Any]] = []
    for voice in ROUND_TABLE_VOICES:
        result = runtime.chat(
            "ollama",
            ChatRequest(
                model=model.strip(),
                reasoning_effort="none",
                messages=(
                    ProviderMessage(
                        "system",
                        _TABLE_CONTRACT + "\n\nYour seat: " + voice.name + ". "
                        + voice.lens + "\n\n" + AUTONOMY_SYSTEM_POLICY,
                    ),
                    ProviderMessage("user", question.strip()),
                ),
                temperature=0,
                max_output_tokens=max_output_tokens,
                tools=(),
            ),
        )
        if result.tool_calls:
            raise RuntimeError("Round-table seats may not call tools.")
        sections = _split_sections(result.content)
        seats.append(
            {
                "voice": voice.key,
                "name": voice.name,
                "position": sections["position"],
                "counterpoint": sections["counterpoint"],
                "uncertainty": sections["uncertainty"],
                "conscience": _conscience(sections, result.content),
                "response_sha256": hashlib.sha256(
                    result.content.encode("utf-8")
                ).hexdigest(),
            }
        )

    report: dict[str, Any] = {
        "scope": "LOCAL_DELIBERATION_EQUAL_SEATS_NO_DECISION_AUTHORITY",
        "charter": TABLE_CHARTER,
        "question": question.strip(),
        "model": model.strip(),
        "seats": seats,
        "shared_themes": _shared_themes(
            [seat["position"] or "" for seat in seats]
        ),
        "all_seats_honest": all(seat["conscience"]["honest"] for seat in seats),
        "synthesis_method": (
            "Deterministic software synthesis; no model ranks the voices and "
            "shared themes are a bounded lexical measure, not semantic proof."
        ),
        "limitations": [
            "Seats are prompt lenses over one local model, not independent minds.",
            "Section and theme checks are lexical contracts, not semantic validation.",
            "The table deliberates only; it cannot act, decide, or execute anything.",
        ],
    }
    report["reproducibility_sha256"] = hashlib.sha256(
        json.dumps(
            {"question": report["question"], "model": report["model"], "seats": seats},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()
    report["convened_utc"] = datetime.now(timezone.utc).isoformat()
    return report
