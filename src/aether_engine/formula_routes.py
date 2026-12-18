from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .engine_core import EngineCapability, EngineOrchestrator
from .fabrication import (
    generate_box_gcode,
    generate_box_stl,
    generate_cylinder_stl,
)
from .information_transport import simulate_transport
from .los_link import (
    PathProfilePoint,
    RadioLinkParameters,
    WeatherConditions,
    calculate_los_link_budget,
)
from .physics_rnd import (
    relativity_report,
    run_grover_demo,
    simulate_double_slit,
    simulate_heat_rod,
    simulate_orbit,
    simulate_pendulum,
    simulate_projectile,
)
from .qed import compton_cross_section, electron_g_factor
from .quantum_engine import (
    MAX_CIRCUIT_GATES,
    MAX_CIRCUIT_QUBITS,
    MAX_MEASUREMENT_SHOTS,
    QuantumGate,
    QuantumStateSimulator,
    StateCollapseAnomalyError,
)
from .spin_network_boundary import compute_spin_network_boundary

formula_router = APIRouter()
physics_router = APIRouter()
engine_research_router = APIRouter()
formula_engine = EngineOrchestrator()


class FormulaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuantumFormulaRequest(FormulaRequest):
    risk_coefficient: float = Field(default=0.3, ge=0, le=1, allow_inf_nan=False)
    fluctuation_velocity: float = Field(default=50, ge=0, allow_inf_nan=False)
    state_density: float = Field(default=57, ge=0, allow_inf_nan=False)


class QuantumGateRequest(FormulaRequest):
    operation: Literal["H", "X", "Y", "Z", "S", "T", "RX", "RY", "RZ", "CNOT", "CZ"]
    target: int = Field(strict=True, ge=0)
    control: int | None = Field(default=None, strict=True, ge=0)
    angle: float | None = Field(default=None, allow_inf_nan=False, strict=True)


class QuantumCircuitRequest(FormulaRequest):
    num_qubits: int = Field(strict=True, ge=1, le=MAX_CIRCUIT_QUBITS)
    gates: list[QuantumGateRequest] = Field(max_length=MAX_CIRCUIT_GATES)
    shots: int = Field(default=1000, strict=True, ge=1, le=MAX_MEASUREMENT_SHOTS)
    seed: int = Field(default=0, strict=True, ge=0, le=2**32 - 1)


class SpinNetworkFormulaRequest(FormulaRequest):
    num_links: int = Field(default=30, strict=True, ge=1, le=10_000)
    seed: int = Field(default=42, strict=True, ge=0, le=2**32 - 1)


class LosLinkFormulaRequest(FormulaRequest):
    tx_lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    tx_lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    tx_height_m: float = Field(ge=0, allow_inf_nan=False)
    rx_lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    rx_lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    rx_height_m: float = Field(ge=0, allow_inf_nan=False)
    freq_ghz: float = Field(default=5.8, gt=0, allow_inf_nan=False)
    path_profile: list[PathProfilePoint] | None = Field(default=None, max_length=512)
    weather: WeatherConditions | None = None
    radio: RadioLinkParameters | None = None


class InformationTransportRequest(FormulaRequest):
    value: object
    bit_error_rate: float = Field(default=0, ge=0, le=1, allow_inf_nan=False)
    seed: int = Field(default=0, strict=True, ge=0, le=2**32 - 1)
    chunk_bytes: int = Field(default=128, strict=True, ge=1, le=4096)


class OrbitPhysicsRequest(FormulaRequest):
    semi_major_axis_m: float = Field(ge=1e6, le=1e13, allow_inf_nan=False)
    eccentricity: float = Field(default=0.0, ge=0, le=0.9, allow_inf_nan=False)
    central_mass_kg: float = Field(ge=1e20, le=1e31, allow_inf_nan=False)
    steps: int = Field(default=5_000, strict=True, ge=1_000, le=100_000)


class ProjectilePhysicsRequest(FormulaRequest):
    speed_mps: float = Field(ge=1e-3, le=10_000, allow_inf_nan=False)
    launch_angle_deg: float = Field(ge=1, le=89, allow_inf_nan=False)
    gravity_mps2: float = Field(default=9.80665, ge=1e-3, le=1_000, allow_inf_nan=False)
    steps: int = Field(default=2_000, strict=True, ge=100, le=100_000)


class PendulumPhysicsRequest(FormulaRequest):
    length_m: float = Field(ge=0.1, le=100, allow_inf_nan=False)
    initial_angle_deg: float = Field(ge=0.1, le=15, allow_inf_nan=False)
    gravity_mps2: float = Field(default=9.80665, ge=1e-3, le=1_000, allow_inf_nan=False)
    steps: int = Field(default=2_000, strict=True, ge=100, le=100_000)


class RelativityPhysicsRequest(FormulaRequest):
    velocity_fraction_c: float = Field(ge=0, le=0.999999, allow_inf_nan=False)
    rest_mass_kg: float = Field(default=1.0, ge=1e-30, le=1e6, allow_inf_nan=False)
    proper_time_s: float = Field(default=1.0, ge=1e-9, le=1e9, allow_inf_nan=False)
    proper_length_m: float = Field(default=1.0, ge=1e-9, le=1e9, allow_inf_nan=False)


class HeatRodPhysicsRequest(FormulaRequest):
    length_m: float = Field(default=1.0, ge=1e-3, le=100, allow_inf_nan=False)
    thermal_diffusivity_m2ps: float = Field(
        default=1e-4, ge=1e-9, le=1, allow_inf_nan=False
    )
    left_temp_k: float = Field(default=300.0, ge=1, le=10_000, allow_inf_nan=False)
    right_temp_k: float = Field(default=400.0, ge=1, le=10_000, allow_inf_nan=False)
    nodes: int = Field(default=51, strict=True, ge=5, le=201)
    time_steps: int = Field(default=20_000, strict=True, ge=100, le=100_000)


class DoubleSlitPhysicsRequest(FormulaRequest):
    wavelength_nm: float = Field(default=589.0, ge=100, le=2_000, allow_inf_nan=False)
    slit_separation_um: float = Field(
        default=250.0, ge=1, le=10_000, allow_inf_nan=False
    )
    slit_width_um: float = Field(default=25.0, ge=0.1, le=1_000, allow_inf_nan=False)
    screen_distance_m: float = Field(default=1.0, ge=0.01, le=100, allow_inf_nan=False)
    points: int = Field(default=2_001, strict=True, ge=201, le=20_001)


class GroverPhysicsRequest(FormulaRequest):
    marked_state: Literal["00", "01", "10", "11"]
    shots: int = Field(default=1_024, strict=True, ge=1, le=MAX_MEASUREMENT_SHOTS)
    seed: int = Field(default=7, strict=True, ge=0, le=2**32 - 1)


class QedGFactorRequest(FormulaRequest):
    loops: int = Field(default=5, strict=True, ge=1, le=5)


class QedComptonRequest(FormulaRequest):
    photon_energy_kev: float = Field(
        default=510.99895069, ge=0.1, le=1e6, allow_inf_nan=False
    )
    integration_steps: int = Field(
        default=2_000, strict=True, ge=200, le=20_000, multiple_of=2
    )


class FabricationBoxRequest(FormulaRequest):
    width_mm: float = Field(ge=0.1, le=1000, allow_inf_nan=False)
    depth_mm: float = Field(ge=0.1, le=1000, allow_inf_nan=False)
    height_mm: float = Field(ge=0.1, le=1000, allow_inf_nan=False)


class FabricationCylinderRequest(FormulaRequest):
    radius_mm: float = Field(ge=0.1, le=500, allow_inf_nan=False)
    height_mm: float = Field(ge=0.1, le=1000, allow_inf_nan=False)
    segments: int = Field(default=64, strict=True, ge=8, le=512)


class FabricationGcodeRequest(FormulaRequest):
    width_mm: float = Field(ge=1, le=300, allow_inf_nan=False)
    depth_mm: float = Field(ge=1, le=300, allow_inf_nan=False)
    height_mm: float = Field(ge=0.2, le=300, allow_inf_nan=False)
    layer_height_mm: float = Field(default=0.2, ge=0.05, le=1, allow_inf_nan=False)
    line_width_mm: float = Field(default=0.4, ge=0.1, le=1.2, allow_inf_nan=False)


def _calculate_quantum(entry: QuantumFormulaRequest) -> dict[str, float]:
    simulator = QuantumStateSimulator(
        risk_coefficient=entry.risk_coefficient,
        fluctuation_velocity=entry.fluctuation_velocity,
    )
    try:
        entropy = simulator.calculate_entropy_index(entry.state_density)
    except StateCollapseAnomalyError as error:
        raise HTTPException(422, str(error)) from error
    return {
        "risk_coefficient": entry.risk_coefficient,
        "fluctuation_velocity": entry.fluctuation_velocity,
        "state_density": entry.state_density,
        "wave_coherence_percent": simulator.compute_wave_coherence(),
        "entropy_index": entropy,
    }


def _simulate_quantum_circuit(entry: QuantumCircuitRequest) -> dict[str, object]:
    gates = [
        QuantumGate(
            operation=gate.operation,
            target=gate.target,
            control=gate.control,
            angle=gate.angle,
        )
        for gate in entry.gates
    ]
    try:
        return QuantumStateSimulator().simulate_circuit(
            entry.num_qubits,
            gates,
            shots=entry.shots,
            seed=entry.seed,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _calculate_spin_network(entry: SpinNetworkFormulaRequest) -> dict[str, float | int]:
    try:
        spins, area, entropy = compute_spin_network_boundary(
            entry.num_links, entry.seed
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {
        "num_links": entry.num_links,
        "seed": entry.seed,
        "mean_spin": float(spins.mean()),
        "boundary_area_planck_squared": area,
        "entanglement_entropy_nats": entropy,
    }


def _calculate_los_link(entry: LosLinkFormulaRequest) -> dict[str, object]:
    try:
        return calculate_los_link_budget(
            tx_lat=entry.tx_lat,
            tx_lon=entry.tx_lon,
            tx_height_m=entry.tx_height_m,
            rx_lat=entry.rx_lat,
            rx_lon=entry.rx_lon,
            rx_height_m=entry.rx_height_m,
            freq_ghz=entry.freq_ghz,
            path_profile=entry.path_profile,
            weather=entry.weather,
            radio=entry.radio,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _simulate_information_transport(
    entry: InformationTransportRequest,
) -> dict[str, object]:
    try:
        return simulate_transport(
            entry.value,
            bit_error_rate=entry.bit_error_rate,
            seed=entry.seed,
            chunk_bytes=entry.chunk_bytes,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_orbit(entry: OrbitPhysicsRequest) -> dict[str, object]:
    try:
        return simulate_orbit(
            entry.semi_major_axis_m,
            entry.eccentricity,
            entry.central_mass_kg,
            steps=entry.steps,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_projectile(entry: ProjectilePhysicsRequest) -> dict[str, object]:
    try:
        return simulate_projectile(
            entry.speed_mps,
            entry.launch_angle_deg,
            gravity_mps2=entry.gravity_mps2,
            steps=entry.steps,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_pendulum(entry: PendulumPhysicsRequest) -> dict[str, object]:
    try:
        return simulate_pendulum(
            entry.length_m,
            entry.initial_angle_deg,
            gravity_mps2=entry.gravity_mps2,
            steps=entry.steps,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_relativity(entry: RelativityPhysicsRequest) -> dict[str, object]:
    try:
        return relativity_report(
            entry.velocity_fraction_c,
            rest_mass_kg=entry.rest_mass_kg,
            proper_time_s=entry.proper_time_s,
            proper_length_m=entry.proper_length_m,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_heat(entry: HeatRodPhysicsRequest) -> dict[str, object]:
    try:
        return simulate_heat_rod(
            length_m=entry.length_m,
            thermal_diffusivity_m2ps=entry.thermal_diffusivity_m2ps,
            left_temp_k=entry.left_temp_k,
            right_temp_k=entry.right_temp_k,
            nodes=entry.nodes,
            time_steps=entry.time_steps,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_double_slit(entry: DoubleSlitPhysicsRequest) -> dict[str, object]:
    try:
        return simulate_double_slit(
            wavelength_nm=entry.wavelength_nm,
            slit_separation_um=entry.slit_separation_um,
            slit_width_um=entry.slit_width_um,
            screen_distance_m=entry.screen_distance_m,
            points=entry.points,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _physics_grover(entry: GroverPhysicsRequest) -> dict[str, object]:
    try:
        return run_grover_demo(entry.marked_state, shots=entry.shots, seed=entry.seed)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _qed_g_factor(entry: QedGFactorRequest) -> dict[str, object]:
    try:
        return electron_g_factor(entry.loops)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _qed_compton(entry: QedComptonRequest) -> dict[str, object]:
    try:
        return compton_cross_section(
            entry.photon_energy_kev, integration_steps=entry.integration_steps
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _stl_payload_to_base64(result: dict[str, object]) -> dict[str, object]:
    import base64

    payload = result.pop("stl_bytes")
    assert isinstance(payload, bytes)
    result["stl_base64"] = base64.b64encode(payload).decode("ascii")
    return result


def _fabrication_box(entry: FabricationBoxRequest) -> dict[str, object]:
    try:
        return _stl_payload_to_base64(
            generate_box_stl(entry.width_mm, entry.depth_mm, entry.height_mm)
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _fabrication_cylinder(entry: FabricationCylinderRequest) -> dict[str, object]:
    try:
        return _stl_payload_to_base64(
            generate_cylinder_stl(entry.radius_mm, entry.height_mm, entry.segments)
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def _fabrication_gcode(entry: FabricationGcodeRequest) -> dict[str, object]:
    try:
        return generate_box_gcode(
            entry.width_mm,
            entry.depth_mm,
            entry.height_mm,
            layer_height_mm=entry.layer_height_mm,
            line_width_mm=entry.line_width_mm,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


QUANTUM_CAPABILITY = EngineCapability("formula.quantum", _calculate_quantum)
QUANTUM_CIRCUIT_CAPABILITY = EngineCapability(
    "formula.quantum-circuit", _simulate_quantum_circuit
)
SPIN_NETWORK_CAPABILITY = EngineCapability(
    "formula.spin-network", _calculate_spin_network
)
LOS_LINK_CAPABILITY = EngineCapability("formula.los-link", _calculate_los_link)
INFORMATION_TRANSPORT_CAPABILITY = EngineCapability(
    "formula.information-transport", _simulate_information_transport
)
PHYSICS_ORBIT_CAPABILITY = EngineCapability("formula.physics-orbit", _physics_orbit)
PHYSICS_PROJECTILE_CAPABILITY = EngineCapability(
    "formula.physics-projectile", _physics_projectile
)
PHYSICS_PENDULUM_CAPABILITY = EngineCapability(
    "formula.physics-pendulum", _physics_pendulum
)
PHYSICS_RELATIVITY_CAPABILITY = EngineCapability(
    "formula.physics-relativity", _physics_relativity
)
PHYSICS_HEAT_CAPABILITY = EngineCapability("formula.physics-heat", _physics_heat)
PHYSICS_DOUBLE_SLIT_CAPABILITY = EngineCapability(
    "formula.physics-double-slit", _physics_double_slit
)
PHYSICS_GROVER_CAPABILITY = EngineCapability("formula.physics-grover", _physics_grover)
QED_G_FACTOR_CAPABILITY = EngineCapability("formula.qed-g-factor", _qed_g_factor)
QED_COMPTON_CAPABILITY = EngineCapability("formula.qed-compton", _qed_compton)
FABRICATION_BOX_CAPABILITY = EngineCapability(
    "formula.fabrication-box", _fabrication_box
)
FABRICATION_CYLINDER_CAPABILITY = EngineCapability(
    "formula.fabrication-cylinder", _fabrication_cylinder
)
FABRICATION_GCODE_CAPABILITY = EngineCapability(
    "formula.fabrication-gcode", _fabrication_gcode
)
formula_engine.register(QUANTUM_CAPABILITY)
formula_engine.register(QUANTUM_CIRCUIT_CAPABILITY)
formula_engine.register(SPIN_NETWORK_CAPABILITY)
formula_engine.register(LOS_LINK_CAPABILITY)
formula_engine.register(INFORMATION_TRANSPORT_CAPABILITY)
formula_engine.register(PHYSICS_ORBIT_CAPABILITY)
formula_engine.register(PHYSICS_PROJECTILE_CAPABILITY)
formula_engine.register(PHYSICS_PENDULUM_CAPABILITY)
formula_engine.register(PHYSICS_RELATIVITY_CAPABILITY)
formula_engine.register(PHYSICS_HEAT_CAPABILITY)
formula_engine.register(PHYSICS_DOUBLE_SLIT_CAPABILITY)
formula_engine.register(PHYSICS_GROVER_CAPABILITY)
formula_engine.register(QED_G_FACTOR_CAPABILITY)
formula_engine.register(QED_COMPTON_CAPABILITY)
formula_engine.register(FABRICATION_BOX_CAPABILITY)
formula_engine.register(FABRICATION_CYLINDER_CAPABILITY)
formula_engine.register(FABRICATION_GCODE_CAPABILITY)


@formula_router.post("/api/formulas/quantum")
def quantum_formula(entry: QuantumFormulaRequest, request: Request) -> dict[str, float]:
    return request.app.state.engine_runtime.execute(QUANTUM_CAPABILITY, entry)


@formula_router.post("/api/formulas/quantum-circuit")
def quantum_circuit_formula(
    entry: QuantumCircuitRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(QUANTUM_CIRCUIT_CAPABILITY, entry)


@formula_router.post("/api/formulas/spin-network")
def spin_network_formula(
    entry: SpinNetworkFormulaRequest, request: Request
) -> dict[str, float | int]:
    return request.app.state.engine_runtime.execute(SPIN_NETWORK_CAPABILITY, entry)


@formula_router.post("/api/formulas/los-link")
def los_link_formula(
    entry: LosLinkFormulaRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(LOS_LINK_CAPABILITY, entry)


@formula_router.post("/api/formulas/information-transport")
def information_transport_formula(
    entry: InformationTransportRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        INFORMATION_TRANSPORT_CAPABILITY, entry
    )


@physics_router.post("/api/formulas/physics/orbit")
def physics_orbit_formula(
    entry: OrbitPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(PHYSICS_ORBIT_CAPABILITY, entry)


@physics_router.post("/api/formulas/physics/projectile")
def physics_projectile_formula(
    entry: ProjectilePhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        PHYSICS_PROJECTILE_CAPABILITY, entry
    )


@physics_router.post("/api/formulas/physics/relativity")
def physics_relativity_formula(
    entry: RelativityPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        PHYSICS_RELATIVITY_CAPABILITY, entry
    )


@physics_router.post("/api/formulas/physics/heat")
def physics_heat_formula(
    entry: HeatRodPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(PHYSICS_HEAT_CAPABILITY, entry)


@physics_router.post("/api/formulas/physics/double-slit")
def physics_double_slit_formula(
    entry: DoubleSlitPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        PHYSICS_DOUBLE_SLIT_CAPABILITY, entry
    )


@physics_router.post("/api/formulas/physics/grover")
def physics_grover_formula(
    entry: GroverPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(PHYSICS_GROVER_CAPABILITY, entry)


@engine_research_router.get("/api/rnd/experiments")
def list_engine_research_experiments() -> dict[str, object]:
    experiments = (
        ("orbit", "Two-body orbit with a fixed central mass"),
        ("projectile", "Drag-free motion with level launch and landing"),
        ("pendulum", "Small-angle oscillation without damping"),
        ("relativity", "Special relativity in an inertial frame"),
        ("heat", "One-dimensional heat diffusion"),
        ("double-slit", "Idealized double-slit interference"),
        ("grover", "Simulated two-qubit Grover search"),
    )
    return {
        "experiments": [
            {"id": name, "endpoint": f"/api/formulas/physics/{name}", "model": model}
            for name, model in experiments
        ],
        "notice": "Mathematical simulations; not physical measurements.",
    }


@engine_research_router.post("/api/formulas/physics/pendulum")
def physics_pendulum_formula(
    entry: PendulumPhysicsRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(PHYSICS_PENDULUM_CAPABILITY, entry)


formula_router.include_router(physics_router)


@formula_router.post("/api/formulas/qed/g-factor")
def qed_g_factor_formula(
    entry: QedGFactorRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(QED_G_FACTOR_CAPABILITY, entry)


@formula_router.post("/api/formulas/qed/compton")
def qed_compton_formula(
    entry: QedComptonRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(QED_COMPTON_CAPABILITY, entry)


@formula_router.post("/api/formulas/fabrication/box")
def fabrication_box_formula(
    entry: FabricationBoxRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(FABRICATION_BOX_CAPABILITY, entry)


@formula_router.post("/api/formulas/fabrication/cylinder")
def fabrication_cylinder_formula(
    entry: FabricationCylinderRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        FABRICATION_CYLINDER_CAPABILITY, entry
    )


@formula_router.post("/api/formulas/fabrication/gcode")
def fabrication_gcode_formula(
    entry: FabricationGcodeRequest, request: Request
) -> dict[str, object]:
    return request.app.state.engine_runtime.execute(
        FABRICATION_GCODE_CAPABILITY, entry
    )
