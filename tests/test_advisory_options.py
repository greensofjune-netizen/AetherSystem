import pytest

from aether_engine.advisory_options import rank_advisory_options


def _option(option_id, *, source="USER", scope=5, evidence=3, benefit=4, feasibility=4, reversibility=4, risk=1):
    return {
        "option_id": option_id,
        "source": source,
        "contributor": source,
        "title": f"Option {option_id}",
        "description": "A reversible proposal for review.",
        "expected_impact": "Potential benefit is not yet verified.",
        "risk_note": "Risks need human review.",
        "evidence_note": "Evidence is supplied by the proposer.",
        "evidence_status": "UNVERIFIED",
        "assumptions": ["The current scope remains applicable."],
        "scores": {
            "scope_fit": scope,
            "evidence_strength": evidence,
            "expected_benefit": benefit,
            "feasibility": feasibility,
            "reversibility": reversibility,
            "risk": risk,
        },
    }


def test_returns_two_highest_scored_options_and_preserves_every_candidate():
    options = [
        _option("low", source="USER", scope=1, evidence=1, benefit=1, risk=4),
        _option("high-user", source="USER"),
        _option("high-darma", source="DARMA"),
        _option("high-table", source="ROUND_TABLE"),
    ]

    result = rank_advisory_options(options)

    assert result["selection_status"] == "TOP_TWO_SHORTLISTED_FOR_HUMAN_REVIEW"
    assert [item["option_id"] for item in result["recommended_options"]] == [
        "high-darma",
        "high-table",
    ]
    assert len(result["all_candidates_preserved"]) == len(options)
    assert result["all_candidates_preserved"][-1]["option_id"] == "low"
    assert result["actions_executed"] is False
    assert result["approval_granted"] is False


def test_equal_scores_are_source_neutral_and_tied_by_identifier():
    result = rank_advisory_options(
        [_option("z-user", source="USER"), _option("a-darma", source="DARMA")]
    )

    assert [item["option_id"] for item in result["recommended_options"]] == [
        "a-darma",
        "z-user",
    ]
    assert result["scoring_method"]["source_neutral"] is True


def test_short_input_does_not_invent_a_second_option():
    result = rank_advisory_options([_option("only-one")])

    assert result["selection_status"] == "ONE_CANDIDATE_ONLY_NO_SECOND_OPTION_INVENTED"
    assert len(result["recommended_options"]) == 1


def test_empty_input_is_reported_without_generated_options():
    result = rank_advisory_options([])

    assert result["selection_status"] == "NO_CANDIDATES_SUBMITTED"
    assert result["recommended_options"] == []


@pytest.mark.parametrize(
    ("mutations", "message"),
    [
        ({"source": "SYSTEM"}, "USER, DARMA, or ROUND_TABLE"),
        (
            {
                "scores": {
                    **_option("score-test")["scores"],
                    "scope_fit": float("nan"),
                }
            },
            "finite score",
        ),
        (
            {
                "scores": {
                    **_option("score-test")["scores"],
                    "scope_fit": 6,
                }
            },
            "from 0 to 5",
        ),
        ({"evidence_status": "CERTAIN"}, "supported status"),
    ],
)
def test_invalid_proposals_are_rejected(mutations, message):
    option = _option("bad")
    option.update(mutations)

    with pytest.raises(ValueError, match=message):
        rank_advisory_options([option])


def test_duplicate_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        rank_advisory_options([_option("same"), _option("same", source="DARMA")])