from decimal import Decimal

import pytest

from harmonic_ecosystem import HarmonicEcosystemSimulator


def test_tick_reports_hypothetical_outputs_without_claiming_service_delivery():
    simulator = HarmonicEcosystemSimulator()

    result = simulator.simulate_tick(
        {
            "market_volume_usd": "250000000.00",
            "scholar_divergence_score": "0.92",
        }
    )

    assert result["assumptions_status"] == "PROVISIONAL_REFERENCE_ONLY_NOT_APPROVED"
    assert result["diagnostic_status"] == "SIMULATION_COMPLETED_NO_EXTERNAL_ACTION"
    assert result["simulated_house_take_usd"] == "13150000.00"
    assert result["simulated_stewardship_contribution_usd"] == "12946175.00"
    assert result["simulated_ecosystem_reserve_usd"] == "512946175.00"
    assert result["education_provisioned"] is False
    assert result["pet_coverage_provisioned"] is False
    assert result["individual_urd_gamma_modifier"] == 2.38


def test_reported_network_flags_select_restricted_simulation_only():
    result = HarmonicEcosystemSimulator().simulate_tick(
        {"network_fracture_active": True}
    )

    assert result["active_phase_state"] == "SIMULATED_RESTRICTED_SCENARIO"
    assert result["xi_state_operator"] == 0.0
    assert result["free_education_scenario"].endswith("NOT_PROVISIONED")
    assert result["reported_network_fracture_flag"] is True


@pytest.mark.parametrize(
    ("inputs", "message"),
    [
        ({"market_volume_usd": -1}, "market_volume_usd"),
        ({"market_volume_usd": float("nan")}, "finite number"),
        ({"scholar_divergence_score": 1.1}, "between 0 and 1"),
        ({"network_fracture_active": "yes"}, "booleans"),
    ],
)
def test_invalid_scenario_inputs_are_rejected(inputs, message):
    with pytest.raises(ValueError, match=message):
        HarmonicEcosystemSimulator().simulate_tick(inputs)


def test_reserve_is_instance_local_and_starts_as_a_simulated_value():
    first = HarmonicEcosystemSimulator()
    second = HarmonicEcosystemSimulator()
    first.simulate_tick({"market_volume_usd": Decimal("100")})

    assert first._simulated_reserve_usd == Decimal("500000005.18")
    assert second._simulated_reserve_usd == Decimal("500000000.00")