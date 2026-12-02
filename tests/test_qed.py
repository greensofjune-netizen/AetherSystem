import asyncio

import httpx
import pytest

from aether_engine.formula_routes import formula_engine
from aether_engine.qed import (
    THOMSON_CROSS_SECTION_M2,
    compton_cross_section,
    electron_g_factor,
)


def test_g_factor_series_converges_to_measured_anomaly():
    schwinger = electron_g_factor(1)
    full = electron_g_factor(5)

    # Schwinger's one-loop term alone lands within a few parts per thousand.
    assert schwinger["anomaly_a_e"] == pytest.approx(1.161409732e-3, rel=1e-8)
    assert schwinger["verification"]["passed"] is True

    # Five loops agree with measurement to ~5e-12; the residual floor is the
    # excluded mass-dependent, hadronic, and electroweak physics.
    assert full["g_factor"] == pytest.approx(2.00231930436, rel=1e-10)
    assert full["verification"]["residual"] < 1e-11
    assert full["verification"]["passed"] is True
    assert "hadronic" in full["verification"]["excluded_contributions"]
    assert len(full["series_terms"]) == 5

    with pytest.raises(ValueError):
        electron_g_factor(0)
    with pytest.raises(ValueError):
        electron_g_factor(6)


def test_compton_integration_matches_closed_form_and_thomson_limit():
    at_511 = compton_cross_section(510.99895069)
    low_energy = compton_cross_section(0.15)

    assert at_511["x_energy_over_electron_mass"] == pytest.approx(1.0)
    assert at_511["thomson_ratio"] == pytest.approx(0.430728, rel=1e-4)
    assert at_511["verification"]["integration_error_fraction"] < 1e-6
    assert at_511["verification"]["passed"] is True

    assert low_energy["thomson_ratio"] == pytest.approx(1.0, abs=1e-3)
    assert low_energy["total_cross_section_m2"] <= THOMSON_CROSS_SECTION_M2
    assert low_energy["verification"]["passed"] is True

    with pytest.raises(ValueError):
        compton_cross_section(0.0)
    with pytest.raises(ValueError):
        compton_cross_section(511.0, integration_steps=201)


def test_qed_capabilities_are_registered_and_exposed_to_the_agent():
    names = formula_engine.capability_names()
    assert "formula.qed-g-factor" in names
    assert "formula.qed-compton" in names

    from aether_engine.aristotle import _PHYSICS_EXPERIMENTS

    assert "qed_g_factor" in _PHYSICS_EXPERIMENTS
    assert "compton" in _PHYSICS_EXPERIMENTS


def test_qed_endpoints_return_verified_results():
    from aether_engine.calculator_api import create_app

    app = create_app(token="test-token")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            g_factor = await client.post(
                "/api/formulas/qed/g-factor",
                headers={"Authorization": "Bearer test-token"},
                json={"loops": 5},
            )
            assert g_factor.status_code == 200
            assert g_factor.json()["verification"]["passed"] is True

            compton = await client.post(
                "/api/formulas/qed/compton",
                headers={"Authorization": "Bearer test-token"},
                json={"photon_energy_kev": 1000.0},
            )
            assert compton.status_code == 200
            assert compton.json()["verification"]["passed"] is True

            rejected = await client.post(
                "/api/formulas/qed/g-factor",
                headers={"Authorization": "Bearer test-token"},
                json={"loops": 9},
            )
            assert rejected.status_code == 422

    try:
        asyncio.run(check())
    finally:
        app.state.engine_runtime.stop()
