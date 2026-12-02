import pytest

from aether_engine.model_providers import ChatResult
from aether_engine.round_table import (
    ROUND_TABLE_VOICES,
    convene_round_table,
)


class ScriptedTableRuntime:
    """Answers per seat lens; asserts seats never receive tools."""

    def __init__(self, dishonest_voice: str | None = None):
        self.dishonest_voice = dishonest_voice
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
        return ChatResult(
            request.model,
            f"POSITION: From the {voice.key} seat, growth needs patient tending "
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

    assert runtime.calls == len(ROUND_TABLE_VOICES) == 4
    assert report["scope"] == "LOCAL_DELIBERATION_EQUAL_SEATS_NO_DECISION_AUTHORITY"
    assert "wood is counted more precious than gold" in report["charter"]
    assert "grants no authority to act" in report["charter"]
    assert [seat["voice"] for seat in report["seats"]] == [
        "scribe", "engineer", "jester", "empath"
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
    assert len(report["seats"]) == 4
    for other in ("scribe", "engineer", "empath"):
        assert seats[other]["conscience"]["honest"] is True


def test_round_table_rejects_unbounded_or_empty_questions():
    runtime = ScriptedTableRuntime()

    with pytest.raises(ValueError, match="non-empty"):
        convene_round_table(runtime, "m", "   ")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="exceeds"):
        convene_round_table(runtime, "m", "x" * 2_001)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Model"):
        convene_round_table(runtime, " ", "A fine question")  # type: ignore[arg-type]
    assert runtime.calls == 0
