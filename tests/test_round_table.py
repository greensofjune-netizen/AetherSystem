import pytest

from aether_engine.model_providers import ChatResult
from aether_engine.round_table import (
    ROUND_TABLE_VOICES,
    convene_round_table,
)


class ScriptedTableRuntime:
    """Answers per seat lens; asserts seats never receive tools."""

    def __init__(
        self,
        dishonest_voice: str | None = None,
        omit_balanced_section: str | None = None,
    ):
        self.dishonest_voice = dishonest_voice
        self.omit_balanced_section = omit_balanced_section
        self.calls = 0

    def chat(self, provider, request):
        assert provider == "ollama"
        assert request.tools == ()
        self.calls += 1
        system = request.messages[0].content
        assert "one equal seat" in system
        assert "Autonomy contract" in system
        voice = next(
            item for item in ROUND_TABLE_VOICES if item.name in system
        )
        if voice.key == self.dishonest_voice:
            return ChatResult(
                request.model,
                "POSITION: This is definitely proven and certainly true beyond "
                "all doubt; growth always wins.",
            )
        if "two-sided balanced analysis" in system:
            sections = {
                "PROPOSITION": "The proposition is that tree planting should be prioritized.",
                "FOR_CASE": "The strongest fair case for growth is improved resilience.",
                "FOR_EVIDENCE": "Evidence: measured growth under suitable conditions.",
                "FOR_UNCERTAINTY": "Uncertainty: results may vary by context.",
                "AGAINST_CASE": "The strongest fair case against growth is resource cost.",
                "AGAINST_EVIDENCE": "Evidence: limited resources can constrain growth.",
                "AGAINST_UNCERTAINTY": "Uncertainty: the scale of the cost is unknown.",
                "ASSESSMENT": "The evidence is mixed and context dependent.",
                "WHAT_WOULD_CHANGE": "Reliable comparative data could change this view.",
            }
            if self.omit_balanced_section:
                sections.pop(self.omit_balanced_section.upper())
            topic = (
                f"TOPIC: {voice.key} proposes seed stewardship.\n"
                if "This is an open agenda." in system
                else ""
            )
            response = topic + "\n".join(
                f"{label}: {text}" for label, text in sections.items()
            )
            return ChatResult(request.model, response)
        topic = (
            f"TOPIC: {voice.key} proposes seed stewardship for discussion.\n"
            if "This is an open agenda." in system
            else ""
        )
        return ChatResult(
            request.model,
            topic
            + f"POSITION: From the {voice.key} seat, growth needs patient tending "
            "and honest evidence before any claim stands.\n"
            "COUNTERPOINT: The strongest objection is that patience can hide "
            "avoidable delay, and tending can become control.\n"
            "UNCERTAINTY: I am uncertain how much evidence is enough; new "
            "observations may change this view.",
        )


def test_round_table_seats_are_equal_complete_and_reproducible():
    runtime = ScriptedTableRuntime()

    report = convene_round_table(
        runtime,  # type: ignore[arg-type]
        "local-test-model",
        "How should a seed become a tree?",
    )

    assert runtime.calls == len(ROUND_TABLE_VOICES) == 12
    assert report["scope"] == "LOCAL_DELIBERATION_EQUAL_SEATS_NO_DECISION_AUTHORITY"
    assert "strength, honor, courage" in report["charter"]
    assert "commitment to all life" in report["charter"]
    assert "never above or below" in report["charter"]
    assert "do not authorize action" in report["charter"]
    assert [seat["voice"] for seat in report["seats"]] == [
        "scribe", "engineer", "jester", "empath", "scientist",
        "mathematician", "botanist", "ethicist", "corpsman",
        "psychologist", "biologist", "zoologist",
    ]
    for seat in report["seats"]:
        assert seat["position"] and seat["counterpoint"] and seat["uncertainty"]
        assert seat["conscience"]["honest"] is True
        assert len(seat["response_sha256"]) == 64
    assert report["all_seats_honest"] is True
    assert "growth" in report["shared_themes"]
    assert len(report["reproducibility_sha256"]) == 64
    assert "no model ranks the voices" in report["synthesis_method"]
    assert any("cannot act" in item for item in report["limitations"])


def test_round_table_conscience_marks_dishonest_seat_without_hiding_it():
    report = convene_round_table(
        ScriptedTableRuntime(dishonest_voice="jester"),  # type: ignore[arg-type]
        "local-test-model",
        "Is the punchline ever worth a false fact?",
    )

    seats = {seat["voice"]: seat for seat in report["seats"]}
    jester = seats["jester"]
    assert jester["conscience"]["honest"] is False
    assert jester["conscience"]["counterpoint_present"] is False
    assert "definitely proven" in jester["conscience"]["forbidden_certainty_present"]
    assert report["all_seats_honest"] is False
    # The incomplete seat is reported, not removed: no voice silences another.
    assert len(report["seats"]) == 12
    for other in (
        "scribe", "engineer", "empath", "scientist", "mathematician",
        "botanist", "ethicist", "corpsman", "psychologist", "biologist",
        "zoologist",
    ):
        assert seats[other]["conscience"]["honest"] is True


def test_open_agenda_returns_a_topic_nomination_from_each_seat():
    report = convene_round_table(
        ScriptedTableRuntime(),  # type: ignore[arg-type]
        "local-test-model",
        "",
        open_agenda=True,
    )

    assert report["mode"] == "open_agenda"
    assert report["question"] == ""
    assert len(report["seats"]) == 12
    assert all(seat["topic"] for seat in report["seats"])


def test_balanced_mode_checks_both_sides_without_ranking_seats():
    report = convene_round_table(
        ScriptedTableRuntime(),  # type: ignore[arg-type]
        "local-test-model",
        "Should a community prioritize planting trees?",
        balanced=True,
    )

    assert report["mode"] == "balanced"
    assert report["balanced"] is True
    assert report["all_seats_balanced"] is True
    assert all(seat["balanced_review"]["complete"] for seat in report["seats"])
    assert all(seat["proposition"] for seat in report["seats"])
    assert all(seat["for_case"] and seat["against_case"] for seat in report["seats"])
    assert "no model ranks the voices" in report["synthesis_method"]


def test_balanced_mode_reports_missing_sections_instead_of_claiming_complete():
    report = convene_round_table(
        ScriptedTableRuntime(omit_balanced_section="against_evidence"),  # type: ignore[arg-type]
        "local-test-model",
        "Should a community prioritize planting trees?",
        balanced=True,
    )

    assert report["all_seats_balanced"] is False
    assert report["seats"][0]["balanced_review"] == {
        "complete": False,
        "missing_sections": ["against_evidence"],
    }


def test_open_agenda_can_also_use_balanced_mode():
    report = convene_round_table(
        ScriptedTableRuntime(),  # type: ignore[arg-type]
        "local-test-model",
        "",
        open_agenda=True,
        balanced=True,
    )

    assert report["mode"] == "open_agenda_balanced"
    assert report["all_seats_balanced"] is True
    assert all(seat["topic"] for seat in report["seats"])


def test_round_table_rejects_unbounded_or_empty_questions():
    runtime = ScriptedTableRuntime()

    with pytest.raises(ValueError, match="non-empty"):
        convene_round_table(runtime, "m", "   ")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="exceeds"):
        convene_round_table(runtime, "m", "x" * 2_001)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Model"):
        convene_round_table(runtime, " ", "A fine question")  # type: ignore[arg-type]
    assert runtime.calls == 0
