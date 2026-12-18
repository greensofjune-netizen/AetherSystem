import asyncio
from math import pi, sqrt

import httpx
import pytest
from fastapi import HTTPException

from aether_engine.autonomy_policy import authorize_agent_capability
from aether_engine.formula_routes import formula_engine
from aether_engine.model_providers import ToolCall
from aether_engine.physics_rnd import (
    GRAVITATIONAL_CONSTANT,
    relativity_report,
    run_grover_demo,
    simulate_double_slit,
    simulate_heat_rod,
    simulate_orbit,
    simulate_pendulum,
    simulate_projectile,
)


def test_orbit_conserves_energy_and_matches_kepler():
    a, e, mass = 7.0e6, 0.3, 5.972e24
    result = simulate_orbit(a, e, mass)

    mu = GRAVITATIONAL_CONSTANT * mass
    assert result["period_s"] == pytest.approx(2 * pi * sqrt(a**3 / mu))
    assert result["periapsis_m"] == pytest.approx(a * (1 - e))
    assert result["apoapsis_m"] == pytest.approx(a * (1 + e))
    assert result["specific_orbital_energy_j_per_kg"] == pytest.approx(-mu / (2 * a))
    verification = result["verification"]
    assert verification["energy_drift_fraction"] < 1e-6
    assert verification["orbit_closure_error_fraction"] < 1e-3
    assert verification["passed"] is True


def test_orbit_rejects_out_of_bounds_inputs():
    with pytest.raises(ValueError):
        simulate_orbit(7.0e6, 0.95, 5.972e24)
    with pytest.raises(ValueError):
        simulate_orbit(1.0, 0.0, 5.972e24)
    with pytest.raises(ValueError):
        simulate_orbit(7.0e6, 0.0, 5.972e24, steps=50.5)  # type: ignore[arg-type]


def test_projectile_matches_textbook_solution():
    result = simulate_projectile(50.0, 30.0)

    g = 9.80665
    assert result["range_m"] == pytest.approx(50.0**2 * sqrt(3) / 2 / g)
    assert result["apex_height_m"] == pytest.approx((50.0 * 0.5) ** 2 / (2 * g))
    verification = result["verification"]
    assert verification["range_error_fraction"] < 1e-6
    assert verification["apex_error_fraction"] < 1e-3
    assert verification["passed"] is True


def test_projectile_schematic_tracks_launch_apex_and_landing():
    result = simulate_projectile(50.0, 30.0)
    schematic = result["schematic"]
    trajectory = schematic["trajectory"]
    assert len(trajectory) == 41
    assert trajectory[0]["x_m"] == 0
    assert trajectory[0]["y_m"] == 0
    assert trajectory[20]["y_m"] == pytest.approx(result["apex_height_m"])
    assert trajectory[20]["velocity_y_mps"] == pytest.approx(0, abs=1e-12)
    assert trajectory[-1]["x_m"] == pytest.approx(result["range_m"])
    assert trajectory[-1]["y_m"] == 0
    assert trajectory[-1]["time_s"] == pytest.approx(result["flight_time_s"])
    assert schematic["gravity_vector_mps2"]["y"] == pytest.approx(-result["gravity_mps2"])


def test_pendulum_matches_small_angle_period_and_conserves_energy():
    result = simulate_pendulum(2.0, 10.0)
    assert result["period_s"] == pytest.approx(2 * pi * sqrt(2.0 / 9.80665))
    assert result["verification"]["passed"] is True
    assert result["verification"]["cycle_closure_error_fraction"] < 1e-6
    assert result["verification"]["energy_drift_fraction"] < 1e-6
    assert "small-angle approximation" in result["assumptions"]
    with pytest.raises(ValueError):
        simulate_pendulum(2.0, 16.0)


def test_relativity_reports_known_gamma_and_invariant():
    result = relativity_report(0.6, proper_time_s=10.0, proper_length_m=8.0)

    assert result["lorentz_gamma"] == pytest.approx(1.25)
    assert result["dilated_time_s"] == pytest.approx(12.5)
    assert result["contracted_length_m"] == pytest.approx(6.4)
    assert result["verification"]["passed"] is True
    with pytest.raises(ValueError):
        relativity_report(1.5)


def test_heat_rod_converges_to_linear_steady_state():
    result = simulate_heat_rod()

    assert result["final_midpoint_temp_k"] == pytest.approx(350.0, abs=0.5)
    verification = result["verification"]
    assert verification["steady_state_deviation_fraction"] < 1e-3
    assert verification["passed"] is True


def test_double_slit_fringes_sit_at_analytic_positions():
    result = simulate_double_slit()

    assert result["fringe_spacing_m"] == pytest.approx(589e-9 * 1.0 / 250e-6)
    assert result["maxima_found"] == 3
    verification = result["verification"]
    assert verification["max_fringe_position_error_fraction"] < 0.01
    assert verification["passed"] is True
    with pytest.raises(ValueError):
        simulate_double_slit(slit_width_um=300.0, slit_separation_um=250.0)


@pytest.mark.parametrize("marked", ["00", "01", "10", "11"])
def test_grover_amplifies_each_marked_state(marked):
    result = run_grover_demo(marked, shots=256)

    assert result["marked_state_probability"] == pytest.approx(1.0, abs=1e-9)
    assert result["measured_marked_fraction"] == 1.0
    assert result["measurement_counts"] == {marked: 256}
    assert result["verification"]["passed"] is True


def test_physics_capabilities_are_registered_with_the_engine():
    names = formula_engine.capability_names()
    for suffix in (
        "orbit", "projectile", "relativity", "heat", "double-slit", "grover"
    ):
        assert f"formula.physics-{suffix}" in names


def test_physics_tool_is_allowlisted_as_read_only():
    decision = authorize_agent_capability("physics_experiment")
    assert decision.allowed
    assert decision.action is not None
    assert decision.action.value == "local_read_only"


def test_engine_api_exposes_research_with_existing_access_policy(monkeypatch):
    from aether_engine.server import app

    monkeypatch.setenv("AETHER_API_TOKEN", "test-engine-token")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            discovery = await client.get("/api/rnd/experiments")
            assert discovery.status_code == 200
            experiments = discovery.json()["experiments"]
            assert {item["id"] for item in experiments} == {
                "orbit", "projectile", "pendulum", "relativity", "heat", "double-slit", "grover",
            }
            assert "not physical measurements" in discovery.json()["notice"]
            paths = (await client.get("/openapi.json")).json()["paths"]
            assert all(item["endpoint"] in paths for item in experiments)
            response = await client.post("/api/formulas/physics/projectile", json={
                "speed_mps": 50, "launch_angle_deg": 30,
            })
            assert response.status_code == 200
            assert len(response.json()["schematic"]["trajectory"]) == 41
            pendulum = await client.post("/api/formulas/physics/pendulum", json={
                "length_m": 2.0, "initial_angle_deg": 10.0,
            })
            assert pendulum.status_code == 200
            assert pendulum.json()["verification"]["passed"] is True
            assert pendulum.json()["period_s"] == pytest.approx(2 * pi * sqrt(2.0 / 9.80665))
            invalid = await client.post("/api/formulas/physics/pendulum", json={
                "length_m": 2.0, "initial_angle_deg": 16.0,
            })
            assert invalid.status_code == 422
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("192.0.2.1", 1)),
            base_url="http://test",
        ) as client:
            response = await client.post("/api/formulas/physics/projectile", json={
                "speed_mps": 50, "launch_angle_deg": 30,
            })
            assert response.status_code == 401
            assert (await client.get("/api/rnd/experiments")).status_code == 401
            authorized = await client.get(
                "/api/rnd/experiments", headers={"X-Aether-Token": "test-engine-token"},
            )
            assert authorized.status_code == 200

    asyncio.run(check())


def test_matrix_physics_tool_executes_and_validates(tmp_path):
    from aether_engine.aristotle import execute_matrix_tools

    results = execute_matrix_tools(
        tmp_path,
        (ToolCall(
            "physics_experiment",
            {"domain": "relativity", "parameters": {"velocity_fraction_c": 0.6}},
        ),),
        include_history=False,
    )
    assert results[0]["tool"] == "physics_experiment"
    assert results[0]["data"]["lorentz_gamma"] == pytest.approx(1.25)

    for arguments in (
        {"domain": "warp_drive"},
        {"domain": "relativity", "parameters": {"velocity_fraction_c": 2.0}},
        {"domain": "orbit"},
        {"domain": "relativity", "parameters": 7},
        {"domain": "relativity", "extra": True},
    ):
        with pytest.raises(HTTPException):
            execute_matrix_tools(
                tmp_path,
                (ToolCall("physics_experiment", arguments),),
                include_history=False,
            )


def test_physics_endpoint_returns_verified_result():
    from aether_engine.calculator_api import create_app

    app = create_app(token="test-token")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            response = await client.post(
                "/api/formulas/physics/grover",
                headers={"Authorization": "Bearer test-token"},
                json={"marked_state": "10", "shots": 64, "seed": 3},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["measurement_counts"] == {"10": 64}
            assert data["verification"]["passed"] is True

            projectile = await client.post(
                "/api/formulas/physics/projectile",
                headers={"Authorization": "Bearer test-token"},
                json={"speed_mps": 50, "launch_angle_deg": 30},
            )
            assert projectile.status_code == 200
            data = projectile.json()
            assert len(data["schematic"]["trajectory"]) == 41
            assert data["schematic"]["trajectory"][-1]["x_m"] == pytest.approx(data["range_m"])
            assert (await client.get(
                "/api/rnd/experiments", headers={"Authorization": "Bearer test-token"},
            )).status_code == 404
            assert (await client.post(
                "/api/formulas/physics/pendulum",
                headers={"Authorization": "Bearer test-token"},
                json={"length_m": 2, "initial_angle_deg": 10},
            )).status_code == 404

            rejected = await client.post(
                "/api/formulas/physics/orbit",
                headers={"Authorization": "Bearer test-token"},
                json={"semi_major_axis_m": 1.0, "central_mass_kg": 5.972e24},
            )
            assert rejected.status_code == 422

    try:
        asyncio.run(check())
    finally:
        app.state.engine_runtime.stop()
