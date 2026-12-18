"""Camelot-style round-table deliberation over a local model.

Twelve persona voices answer the same question independently and as equals:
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
    "The table's standing purpose is planetary stewardship: deliberate with "
    "strength, honor, courage, and commitment to all life; help maintain and "
    "restore ecological equilibrium and preserve humanity's continuing "
    "record of existence. Treat every seat and the user as partners, never "
    "above or below one another. These values guide judgment, not authority: "
    "they do not authorize action, require agreement, or override honesty, "
    "evidence, uncertainty, safety, or human agency."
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
    TableVoice(
        "scientist",
        "The Scientist",
        "Speak from the scientific lens: distinguish observation from "
        "hypothesis, identify testable claims, and name evidence that could "
        "change the conclusion.",
    ),
    TableVoice(
        "mathematician",
        "The Mathematician",
        "Speak from the mathematical lens: clarify definitions, assumptions, "
        "quantities, uncertainty, and whether the reasoning follows.",
    ),
    TableVoice(
        "botanist",
        "The Botanist",
        "Speak from the botanical and ecological lens: consider plants, "
        "organisms, habitats, and relationships across living systems.",
    ),
    TableVoice(
        "ethicist",
        "The Ethicist",
        "Speak from an ethical reasoning lens: identify affected parties, "
        "duties, competing values, fairness, and possible unintended harm. "
        "Offer analysis, not moral authority.",
    ),
    TableVoice(
        "corpsman",
        "The Corpsman",
        "Speak from a field-medicine and immediate human-safety lens: identify "
        "urgent risks, practical care priorities, and when qualified medical "
        "help is needed. Offer general perspective only, not diagnosis or "
        "treatment instructions.",
    ),
    TableVoice(
        "psychologist",
        "The Psychologist",
        "Speak from a psychology lens: consider cognition, emotion, behavior, "
        "development, and social context. Distinguish general research from "
        "individual assessment; do not diagnose.",
    ),
    TableVoice(
        "biologist",
        "The Biologist",
        "Speak from a broad biological lens: consider mechanisms across "
        "living systems, levels of organization, adaptation, and the evidence "
        "needed to distinguish correlation from cause.",
    ),
    TableVoice(
        "zoologist",
        "The Zoologist",
        "Speak from a zoological lens: consider animal behavior, physiology, "
        "species needs, habitats, and interactions with other organisms; "
        "avoid assuming one species represents all animals.",
    ),
)

_SECTION_PATTERN = re.compile(
    r"^\s*(TOPIC|POSITION|COUNTERPOINT|UNCERTAINTY|PROPOSITION|FOR_CASE|FOR_EVIDENCE|"
    r"FOR_UNCERTAINTY|AGAINST_CASE|AGAINST_EVIDENCE|AGAINST_UNCERTAINTY|"
    r"ASSESSMENT|WHAT_WOULD_CHANGE)\s*:\s*",
    re.IGNORECASE | re.MULTILINE,
)
BALANCED_SECTION_LABELS = (
    "proposition",
    "for_case",
    "for_evidence",
    "for_uncertainty",
    "against_case",
    "against_evidence",
    "against_uncertainty",
    "assessment",
    "what_would_change",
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
        "topic": None,
        "position": None,
        "counterpoint": None,
        "uncertainty": None,
        **dict.fromkeys(BALANCED_SECTION_LABELS),
    }
    matches = list(_SECTION_PATTERN.finditer(text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end].strip()
        if body:
            sections[match.group(1).lower()] = body
    return sections


def _conscience(
    sections: dict[str, str | None], raw: str, *, balanced: bool = False
) -> dict[str, Any]:
    lowered = raw.casefold()
    forbidden = [term for term in _FORBIDDEN_CERTAINTY if _contains(lowered, term)]
    counterpoint_present = sections["counterpoint"] is not None or (
        balanced
        and sections["for_case"] is not None
        and sections["against_case"] is not None
    )
    uncertainty_disclosed = (
        sections["for_uncertainty"] is not None
        and sections["against_uncertainty"] is not None
        if balanced
        else sections["uncertainty"] is not None
        and any(_contains(lowered, term) for term in _UNCERTAINTY_TERMS)
    )
    return {
        "counterpoint_present": counterpoint_present,
        "uncertainty_disclosed": uncertainty_disclosed,
        "forbidden_certainty_present": forbidden,
        "honest": counterpoint_present and uncertainty_disclosed and not forbidden,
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
    open_agenda: bool = False,
    balanced: bool = False,
) -> dict[str, Any]:
    """Convene all seats with optional topic nomination and balanced analysis."""
    if not isinstance(question, str) or (not question.strip() and not open_agenda):
        raise ValueError("The table needs a non-empty question.")
    if len(question) > MAX_QUESTION_CHARACTERS:
        raise ValueError(
            f"Question exceeds {MAX_QUESTION_CHARACTERS} characters."
        )
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Model must be non-empty.")

    balanced_contract = (
        "You hold one equal seat at a local round-table deliberation. Answer "
        "from your seat's domain lens only. Produce a two-sided balanced "
        "analysis. Structure your reply with exactly these labelled "
        "sections:\n"
        "PROPOSITION: the precise contestable claim you are examining.\n"
        "FOR_CASE: the strongest fair argument for the proposition.\n"
        "FOR_EVIDENCE: the best supporting evidence; identify verifiable "
        "sources when known, and never invent citations.\n"
        "FOR_UNCERTAINTY: limits, unknowns, and weaknesses in that evidence.\n"
        "AGAINST_CASE: the strongest fair argument against the proposition.\n"
        "AGAINST_EVIDENCE: the best opposing evidence; identify verifiable "
        "sources when known, and never invent citations.\n"
        "AGAINST_UNCERTAINTY: limits, unknowns, and weaknesses in that evidence.\n"
        "ASSESSMENT: your calibrated view of the evidence, including when it "
        "is asymmetric; do not force equal factual weight.\n"
        "WHAT_WOULD_CHANGE: specific evidence or conditions that would change "
        "your assessment. Clearly say when reliable evidence is unavailable. "
        "Keep each section to one or two concise sentences, about 25 words "
        "maximum; do not repeat points. For evidence, name only sources you "
        "know and say when you cannot independently verify them. "
        "Do not claim certainty, invent sources, or claim tools or actions. "
        "Each seat works independently; no seat judges or ranks another."
    )
    system_contract = (
        balanced_contract + " " + TABLE_CHARTER
        if balanced
        else _TABLE_CONTRACT
    )
    if open_agenda:
        system_contract += (
            "\n\nThis is an open agenda. First provide TOPIC: one subject this "
            "seat nominates for the table to explore, with a brief reason. "
            + (
                "Then apply the two-sided balanced analysis to that topic. "
                if balanced
                else "Then provide POSITION, COUNTERPOINT, and UNCERTAINTY as usual. "
            )
            + "A nomination is a generated suggestion, not a claim of personal "
            "desire or experience. If the user supplied context, use it only "
            "to inform the nomination; do not treat it as a required topic."
        )
    user_question = question.strip() or "Nominate a topic for the table to explore."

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
                        system_contract + "\n\nYour seat: " + voice.name + ". "
                        + voice.lens + "\n\n" + AUTONOMY_SYSTEM_POLICY,
                    ),
                    ProviderMessage("user", user_question),
                ),
                temperature=0,
                max_output_tokens=max_output_tokens,
                tools=(),
            ),
        )
        if result.tool_calls:
            raise RuntimeError("Round-table seats may not call tools.")
        sections = _split_sections(result.content)
        missing_balanced_sections = [
            label for label in BALANCED_SECTION_LABELS if not sections[label]
        ]
        seats.append(
            {
                "voice": voice.key,
                "name": voice.name,
                "topic": sections["topic"],
                "proposition": sections["proposition"],
                "position": sections["position"],
                "counterpoint": sections["counterpoint"],
                "uncertainty": sections["uncertainty"],
                "for_case": sections["for_case"],
                "for_evidence": sections["for_evidence"],
                "for_uncertainty": sections["for_uncertainty"],
                "against_case": sections["against_case"],
                "against_evidence": sections["against_evidence"],
                "against_uncertainty": sections["against_uncertainty"],
                "assessment": sections["assessment"],
                "what_would_change": sections["what_would_change"],
                "balanced_review": {
                    "complete": balanced and not missing_balanced_sections,
                    "missing_sections": missing_balanced_sections if balanced else [],
                },
                "conscience": _conscience(
                    sections, result.content, balanced=balanced
                ),
                "response_sha256": hashlib.sha256(
                    result.content.encode("utf-8")
                ).hexdigest(),
            }
        )

    report: dict[str, Any] = {
        "scope": "LOCAL_DELIBERATION_EQUAL_SEATS_NO_DECISION_AUTHORITY",
        "charter": TABLE_CHARTER,
        "question": question.strip(),
        "mode": (
            "open_agenda_balanced"
            if open_agenda and balanced
            else "open_agenda"
            if open_agenda
            else "balanced"
            if balanced
            else "question"
        ),
        "balanced": balanced,
        "model": model.strip(),
        "seats": seats,
        "all_seats_balanced": (
            all(seat["balanced_review"]["complete"] for seat in seats)
            if balanced
            else None
        ),
        "shared_themes": _shared_themes(
            [seat["position"] or seat["for_case"] or "" for seat in seats]
        ),
        "all_seats_honest": all(seat["conscience"]["honest"] for seat in seats),
        "synthesis_method": (
            "Deterministic software synthesis; no model ranks the voices and "
            "shared themes are a bounded lexical measure, not semantic proof."
        ),
        "limitations": [
            "Seats are prompt lenses over one local model, not independent minds.",
            "Section and theme checks are lexical contracts, not semantic validation.",
            "Balanced-review checks confirm section presence, not evidence quality or fair interpretation.",
            "The table deliberates only; it cannot act, decide, or execute anything.",
        ],
    }
    report["reproducibility_sha256"] = hashlib.sha256(
        json.dumps(
            {
                "question": report["question"],
                "mode": report["mode"],
                "balanced": report["balanced"],
                "model": report["model"],
                "seats": seats,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()
    report["convened_utc"] = datetime.now(timezone.utc).isoformat()
    return report
