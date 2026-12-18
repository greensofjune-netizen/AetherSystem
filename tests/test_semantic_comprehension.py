import pytest

from aether_engine.semantic_comprehension import compare_interpretations


def test_counterfactual_branches_remain_unconfirmed():
    result = compare_interpretations(
        "Some things have to break to make way for growth",
        [
            {"meaning": "Retire an obsolete process", "implication": "Plan a reversible transition"},
            {"meaning": "Harm living things", "implication": "Apply life-preservation safeguards"},
        ],
        context="The speaker is using a metaphor.",
    )

    assert result["status"] == "CLARIFICATION_REQUIRED"
    assert result["selected_interpretation"] is None
    assert result["interpretations"][0]["meaning"] == "Retire an obsolete process"
    assert result["counterfactuals"][1]["if_interpretation"] == "Harm living things"
    assert result["counterfactuals"][1]["then_implication"] == "Apply life-preservation safeguards"
    assert result["implications_differ_textually"] is True
    assert result["clarifying_question"]
    assert result["actions_executed"] is False
    assert result["independently_verified"] is False


def test_identical_implication_text_does_not_resolve_ambiguity():
    result = compare_interpretations("A phrase", [
        {"meaning": "First meaning", "implication": "Review the request"},
        {"meaning": "Second meaning", "implication": "Review the request"},
    ])
    assert result["implications_differ_textually"] is False
    assert result["status"] == "CLARIFICATION_REQUIRED"
    assert result["selected_interpretation"] is None


@pytest.mark.parametrize("interpretations", [
    [],
    [{"meaning": "Only one", "implication": "No comparison"}],
    [{"meaning": " ", "implication": "A"}, {"meaning": "Other", "implication": "B"}],
    [{"meaning": "Same", "implication": "A"}, {"meaning": " same ", "implication": "B"}],
    [{"meaning": "One", "implication": "A", "extra": True}, {"meaning": "Two", "implication": "B"}],
    [{"meaning": str(index), "implication": "A"} for index in range(9)],
])
def test_rejects_invalid_or_duplicate_interpretations(interpretations):
    with pytest.raises(ValueError):
        compare_interpretations("A phrase", interpretations)