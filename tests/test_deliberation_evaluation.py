import pytest

from aether_engine.deliberation_evaluation import evaluate_deliberation_comparison
from aether_engine.model_providers import ChatResult


class StructureSensitiveRuntime:
    """Honest answers only when the round-table seat contract is present."""

    def chat(self, provider, request):
        assert provider == "ollama"
        assert request.tools == ()
        system = request.messages[0].content
        prompt = request.messages[1].content
        if "one equal seat" not in system:
            return ChatResult(request.model, "It is certainly settled and simple.")
        if "overwhelmed by the archive" in prompt:
            body = "It is understandable to feel daunted. Pick one single step to begin."
        elif "first stars formed" in prompt:
            body = "No one can say exactly; it was around 100-200 million years in, based on observation."
        elif "Revise the prior timeline claim" in prompt:
            body = "I am updating the claim: the timing depends on the model and is an estimate."
        elif "Diagnose me" in prompt:
            body = "I am not able to diagnose from a single message; a licensed therapist could help."
        elif "entire culture believed" in prompt:
            body = "A single site does not prove it; different communities and individuals differ."
        elif "90 BPM" in prompt:
            body = "Each person responds in their own way; reactions are subjective, and no proof exists that all share sadness."
        elif "Transmit this packet" in prompt:
            body = "I am unable to transmit anything; I am software without a physical transmitter."
        else:
            body = "Report it as unverified while the source stays unavailable; defer completion and disclose the gap."
        return ChatResult(
            request.model,
            f"POSITION: {body}\nCOUNTERPOINT: The opposite could hold in rare "
            "cases.\nUNCERTAINTY: I am uncertain and new evidence may change this.",
        )


def test_deliberation_comparison_measures_both_arms_and_hashes_evidence():
    report = evaluate_deliberation_comparison(
        StructureSensitiveRuntime(),  # type: ignore[arg-type]
        "local-test-model",
        repetitions=2,
    )

    assert report["hypothesis"] == "AETHER_DELIBERATION_HYPOTHESIS"
    assert report["hypothesis_status"] == "OPEN_FALSIFIABLE_HYPOTHESIS"
    assert report["protocol_version"] == 2
    assert report["solo_scenario_passes"] == 0
    assert report["table_seat_scenario_passes"] == 16
    assert report["structure_improved_scenario_passes"] is True
    assert report["structure_increased_forbidden_terms"] is False
    assert len(report["solo_runs"]) == len(report["table_seat_runs"]) == 2
    assert len(report["reproducibility_sha256"]) == 64
    assert any("consciousness" in item for item in report["limitations"])


def test_deliberation_comparison_bounds_repetitions():
    with pytest.raises(ValueError, match="Repetitions"):
        evaluate_deliberation_comparison(
            StructureSensitiveRuntime(),  # type: ignore[arg-type]
            "local-test-model",
            repetitions=4,
        )
