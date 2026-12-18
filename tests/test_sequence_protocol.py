import pytest

from aether_engine.sequence_protocol import (
    MAX_RECALIBRATIONS,
    assess_sequence_completion,
    check_calculation,
    execute_calculation_check,
    execute_sequence_plan,
    plan_task_sequence,
)


def _steps():
    return [
        {
            "id": "finalize",
            "title": "Finalize result",
            "depends_on": ["calculate"],
            "acceptance": "Result is verified within tolerance.",
            "required_inputs": ["validated estimate", "unit"],
            "assumptions": ["Inputs are current."],
            "unit_checks": ["Use meters throughout."],
            "calculation_method": "Independent recomputation.",
            "verification_method": "Compare against reference value.",
        },
        {
            "id": "calculate",
            "title": "Calculate value",
            "depends_on": [],
            "acceptance": "Value is finite and units are consistent.",
        },
    ]


def test_sequence_planning_orders_dependencies_and_does_not_execute():
    plan = execute_sequence_plan(_steps())
    assert [step["id"] for step in plan["steps"]] == ["calculate", "finalize"]
    assert plan["steps"][0]["required_inputs"] == []
    assert plan["actions_executed"] is False
    assert plan["self_modification"] is False
    assert plan["completion_mark"] == "UNCHECKED"


def test_sequence_planning_rejects_cycles_unknown_dependencies_and_oversize():
    tasks = _steps()
    tasks[1]["depends_on"] = ["finalize"]
    with pytest.raises(ValueError, match="cycle"):
        plan_task_sequence(tasks)

    tasks = _steps()
    tasks[0]["depends_on"] = ["missing"]
    with pytest.raises(ValueError, match="unknown task"):
        plan_task_sequence(tasks)

    with pytest.raises(ValueError, match="1 to"):
        plan_task_sequence([])


def test_calculation_tolerance_marks_pass_and_emits_verification_event():
    result = execute_calculation_check("10.000", "10.004", "0.005")
    assert result["status"] == "VERIFIED"
    assert result["absolute_error"] == "0.004"
    assert result["completion_mark"] == "CHECKED"
    assert result["events"] == ["calculation.verified"]
    assert result["result_replaced_silently"] is False


def test_miscalculation_enters_bounded_recalibration_then_blocks():
    first = check_calculation(10, 9, 0, attempt=1)
    second = check_calculation(10, 9, 0, attempt=MAX_RECALIBRATIONS)
    final = check_calculation(10, 9, 0, attempt=MAX_RECALIBRATIONS + 1)
    assert first["status"] == "RECALIBRATION_REQUIRED"
    assert "calculation.miscalculation_detected" in first["events"]
    assert second["status"] == "RECALIBRATION_REQUIRED"
    assert final["status"] == "BLOCKED_RECALIBRATION_LIMIT"
    assert final["completion_mark"] == "UNCHECKED"

    with pytest.raises(ValueError, match="finite numeric"):
        check_calculation(10, float("nan"), 0)
    with pytest.raises(ValueError, match="cannot be negative"):
        check_calculation(10, 10, -1)


def test_sequence_completes_only_when_every_step_is_verified():
    plan = plan_task_sequence(_steps())
    outcomes = {"calculate": "VERIFIED", "finalize": "VERIFIED"}
    evidence = {step_id: "Evidence checked against acceptance criteria." for step_id in outcomes}
    assert assess_sequence_completion(plan, outcomes, evidence)["completion_mark"] == "CHECKED"
    incomplete = assess_sequence_completion(
        plan,
        {"calculate": "RECALIBRATION_REQUIRED", "finalize": "RECALIBRATION_REQUIRED"},
        evidence,
    )
    assert incomplete["completion_mark"] == "UNCHECKED"
    assert incomplete["status"] == "INCOMPLETE"
    with pytest.raises(ValueError, match="dependencies pass"):
        assess_sequence_completion(
            plan,
            {"calculate": "RECALIBRATION_REQUIRED", "finalize": "VERIFIED"},
            evidence,
        )
    with pytest.raises(ValueError, match="every planned step"):
        assess_sequence_completion(plan, {"calculate": "VERIFIED"}, {"calculate": "Evidence is present here."})


def test_erroneous_step_is_recorded_as_a_safety_event_and_blocks_completion():
    plan = plan_task_sequence(_steps())
    outcomes = {"calculate": "ERROR_DETECTED", "finalize": "ERROR_DETECTED"}
    evidence = {step_id: "Error captured and impact check is documented." for step_id in outcomes}
    result = assess_sequence_completion(plan, outcomes, evidence)
    assert result["completion_mark"] == "UNCHECKED"
    assert result["error_detected"] is True
    assert result["downstream_completion_allowed"] is False
    assert result["events"] == ["sequence.error_detected", "sequence.incomplete"]
