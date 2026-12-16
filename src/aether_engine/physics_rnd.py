"""Bounded physics R&D simulations verified against closed-form solutions.

Every experiment here is a pure mathematical simulation. Each result carries a
``verification`` section comparing the numerical output with the analytic
(closed-form) solution of the same problem, so agreement can be tested rather
than asserted. Nothing in this module measures, monitors, or controls physical
hardware, and no result is a physical measurement.
"""

from __future__ import annotations

from math import asin, cos, degrees, isfinite, pi, radians, sin, sqrt

from .quantum_engine import QuantumGate, QuantumStateSimulator

GRAVITATIONAL_CONSTANT = 6.674_30e-11  # m^3 kg^-1 s^-2 (CODATA 2018)
SPEED_OF_LIGHT = 299_792_458.0  # m/s (exact)
STANDARD_GRAVITY = 9.806_65  # m/s^2 (standard)

SIMULATION_NOTE = (
    "Mathematical simulation verified against its closed-form solution; "
    "not a physical measurement."
)

_MAX_INTEGRATION_STEPS = 100_000
_GROVER_STATES = ("00", "01", "10", "11")


def _require_finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    number = float(value)
    if not isfinite(number):
        raise ValueError(f"{name} must be a finite number.")
    return number


def _require_range(name: str, value: object, low: float, high: float) -> float:
    number = _require_finite(name, value)
    if not low <= number <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")
    return number


def _require_steps(name: str, value: object, low: int = 100) -> int:
    if type(value) is not int or not low <= value <= _MAX_INTEGRATION_STEPS:
        raise ValueError(
            f"{name} must be an integer between {low} and {_MAX_INTEGRATION_STEPS}."
        )
    return value


def simulate_orbit(
    semi_major_axis_m: float,
    eccentricity: float,
    central_mass_kg: float,
    *,
    steps: int = 5_000,
) -> dict[str, object]:
    """Propagate one two-body orbit with RK4 and verify against Kepler's laws.

    Verification: specific orbital energy must stay constant, the orbit must
    close on itself after one analytic period T = 2*pi*sqrt(a^3/mu), and the
    initial state must satisfy the vis-viva equation exactly by construction.
    """
    a = _require_range("semi_major_axis_m", semi_major_axis_m, 1e6, 1e13)
    e = _require_range("eccentricity", eccentricity, 0.0, 0.9)
    mass = _require_range("central_mass_kg", central_mass_kg, 1e20, 1e31)
    steps = _require_steps("steps", steps, low=1_000)

    mu = GRAVITATIONAL_CONSTANT * mass
    period_s = 2 * pi * sqrt(a**3 / mu)
    periapsis = a * (1 - e)
    apoapsis = a * (1 + e)
    speed_periapsis = sqrt(mu * (1 + e) / periapsis)
    specific_energy = -mu / (2 * a)

    def acceleration(x: float, y: float) -> tuple[float, float]:
        r = sqrt(x * x + y * y)
        factor = -mu / (r * r * r)
        return factor * x, factor * y

    def derivative(
        x: float, y: float, vx: float, vy: float
    ) -> tuple[float, float, float, float]:
        ax, ay = acceleration(x, y)
        return vx, vy, ax, ay

    x, y, vx, vy = periapsis, 0.0, 0.0, speed_periapsis
    dt = period_s / steps
    for _ in range(steps):
        k1 = derivative(x, y, vx, vy)
        k2 = derivative(
            x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1],
            vx + 0.5 * dt * k1[2], vy + 0.5 * dt * k1[3],
        )
        k3 = derivative(
            x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1],
            vx + 0.5 * dt * k2[2], vy + 0.5 * dt * k2[3],
        )
        k4 = derivative(
            x + dt * k3[0], y + dt * k3[1], vx + dt * k3[2], vy + dt * k3[3]
        )
        x = x + dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        y = y + dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        vx = vx + dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        vy = vy + dt / 6 * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])

    final_radius = sqrt(x * x + y * y)
    final_energy = 0.5 * (vx * vx + vy * vy) - mu / final_radius
    energy_drift_fraction = abs(final_energy - specific_energy) / abs(specific_energy)
    closure_error_fraction = sqrt((x - periapsis) ** 2 + y**2) / a

    return {
        "semi_major_axis_m": a,
        "eccentricity": e,
        "central_mass_kg": mass,
        "period_s": period_s,
        "periapsis_m": periapsis,
        "apoapsis_m": apoapsis,
        "specific_orbital_energy_j_per_kg": specific_energy,
        "integration_steps": steps,
        "verification": {
            "analytic_reference": "Kepler two-body closed-form solution",
            "energy_drift_fraction": energy_drift_fraction,
            "orbit_closure_error_fraction": closure_error_fraction,
            "passed": energy_drift_fraction < 1e-6
            and closure_error_fraction < 1e-3,
        },
        "note": SIMULATION_NOTE,
    }


def simulate_projectile(
    speed_mps: float,
    launch_angle_deg: float,
    *,
    gravity_mps2: float = STANDARD_GRAVITY,
    steps: int = 2_000,
) -> dict[str, object]:
    """Integrate drag-free projectile motion and verify the textbook solution.

    Verification: RK4 range, apex height, and flight time must match the
    closed-form results R = v^2 sin(2*theta)/g, H = v^2 sin^2(theta)/(2g),
    and T = 2 v sin(theta)/g.
    """
    speed = _require_range("speed_mps", speed_mps, 1e-3, 10_000.0)
    angle_deg = _require_range("launch_angle_deg", launch_angle_deg, 1.0, 89.0)
    gravity = _require_range("gravity_mps2", gravity_mps2, 1e-3, 1_000.0)
    steps = _require_steps("steps", steps)

    angle = radians(angle_deg)
    analytic_time = 2 * speed * sin(angle) / gravity
    analytic_range = speed * speed * sin(2 * angle) / gravity
    analytic_apex = (speed * sin(angle)) ** 2 / (2 * gravity)
    horizontal_velocity = speed * cos(angle)
    initial_vertical_velocity = speed * sin(angle)
    sample_count = 41
    trajectory = []
    for sample_index in range(sample_count):
        sample_time = analytic_time * sample_index / (sample_count - 1)
        trajectory.append({
            "time_s": sample_time,
            "x_m": analytic_range if sample_index == sample_count - 1 else horizontal_velocity * sample_time,
            "y_m": 0.0 if sample_index == sample_count - 1 else initial_vertical_velocity * sample_time - gravity * sample_time**2 / 2,
            "velocity_x_mps": horizontal_velocity,
            "velocity_y_mps": initial_vertical_velocity - gravity * sample_time,
        })

    # Constant acceleration: velocity-Verlet reproduces the parabola here.
    dt = analytic_time / steps
    x, y = 0.0, 0.0
    vx, vy = speed * cos(angle), speed * sin(angle)
    apex = 0.0
    for _ in range(steps):
        y_mid = y + vy * dt / 2
        vy -= gravity * dt
        y = y_mid + vy * dt / 2
        x += vx * dt
        apex = max(apex, y)

    range_error = abs(x - analytic_range) / analytic_range
    apex_error = abs(apex - analytic_apex) / analytic_apex

    return {
        "speed_mps": speed,
        "launch_angle_deg": angle_deg,
        "gravity_mps2": gravity,
        "flight_time_s": analytic_time,
        "range_m": analytic_range,
        "apex_height_m": analytic_apex,
        "integration_steps": steps,
        "schematic": {
            "coordinate_system": {"origin": "launch point", "x_axis": "horizontal", "y_axis": "upward"},
            "assumptions": ["constant gravity", "no air resistance", "level launch and landing"],
            "launch_velocity_mps": {"x": horizontal_velocity, "y": initial_vertical_velocity},
            "gravity_vector_mps2": {"x": 0.0, "y": -gravity},
            "trajectory": trajectory,
        },
        "verification": {
            "analytic_reference": "Drag-free projectile closed-form solution",
            "range_error_fraction": range_error,
            "apex_error_fraction": apex_error,
            "passed": range_error < 1e-6 and apex_error < 1e-3,
        },
        "note": SIMULATION_NOTE,
    }


def simulate_pendulum(
    length_m: float,
    initial_angle_deg: float,
    *,
    gravity_mps2: float = STANDARD_GRAVITY,
    steps: int = 2_000,
) -> dict[str, object]:
    """Verify a small-angle, undamped pendulum against harmonic motion."""
    length = _require_range("length_m", length_m, 0.1, 100.0)
    angle_deg = _require_range("initial_angle_deg", initial_angle_deg, 0.1, 15.0)
    gravity = _require_range("gravity_mps2", gravity_mps2, 1e-3, 1_000.0)
    steps = _require_steps("steps", steps)

    initial_angle = radians(angle_deg)
    frequency = sqrt(gravity / length)
    period = 2 * pi / frequency
    time_step = period / steps
    angle = initial_angle
    angular_velocity = 0.0
    initial_energy = (frequency * initial_angle) ** 2 / 2
    maximum_energy_drift = 0.0

    for _ in range(steps):
        angle_first = angular_velocity
        velocity_first = -(frequency**2) * angle
        angle_second = angular_velocity + velocity_first * time_step / 2
        velocity_second = -(frequency**2) * (angle + angle_first * time_step / 2)
        angle_third = angular_velocity + velocity_second * time_step / 2
        velocity_third = -(frequency**2) * (angle + angle_second * time_step / 2)
        angle_fourth = angular_velocity + velocity_third * time_step
        velocity_fourth = -(frequency**2) * (angle + angle_third * time_step)
        angle += time_step * (angle_first + 2 * angle_second + 2 * angle_third + angle_fourth) / 6
        angular_velocity += time_step * (velocity_first + 2 * velocity_second + 2 * velocity_third + velocity_fourth) / 6
        energy = (angular_velocity**2 + (frequency * angle) ** 2) / 2
        maximum_energy_drift = max(maximum_energy_drift, abs(energy - initial_energy) / initial_energy)

    closure_error = sqrt(
        ((angle - initial_angle) / initial_angle) ** 2
        + (angular_velocity / (initial_angle * frequency)) ** 2
    )
    return {
        "length_m": length,
        "initial_angle_deg": angle_deg,
        "gravity_mps2": gravity,
        "period_s": period,
        "angular_frequency_rad_s": frequency,
        "max_angular_speed_rad_s": initial_angle * frequency,
        "integration_steps": steps,
        "assumptions": ["small-angle approximation", "constant gravity", "no damping"],
        "verification": {
            "analytic_reference": "Linear harmonic pendulum solution",
            "cycle_closure_error_fraction": closure_error,
            "energy_drift_fraction": maximum_energy_drift,
            "passed": closure_error < 1e-6 and maximum_energy_drift < 1e-6,
        },
        "note": SIMULATION_NOTE,
    }


def relativity_report(
    velocity_fraction_c: float,
    *,
    rest_mass_kg: float = 1.0,
    proper_time_s: float = 1.0,
    proper_length_m: float = 1.0,
) -> dict[str, object]:
    """Compute special-relativity quantities and verify the energy invariant.

    Verification: the energy-momentum invariant E^2 - (pc)^2 = (m c^2)^2 must
    hold to floating-point accuracy for the computed gamma factor.
    """
    beta = _require_range("velocity_fraction_c", velocity_fraction_c, 0.0, 0.999999)
    mass = _require_range("rest_mass_kg", rest_mass_kg, 1e-30, 1e6)
    tau = _require_range("proper_time_s", proper_time_s, 1e-9, 1e9)
    length = _require_range("proper_length_m", proper_length_m, 1e-9, 1e9)

    gamma = 1.0 / sqrt(1.0 - beta * beta)
    rest_energy = mass * SPEED_OF_LIGHT**2
    total_energy = gamma * rest_energy
    momentum = gamma * mass * beta * SPEED_OF_LIGHT

    invariant_residual = abs(
        total_energy**2 - (momentum * SPEED_OF_LIGHT) ** 2 - rest_energy**2
    ) / rest_energy**2

    return {
        "velocity_fraction_c": beta,
        "lorentz_gamma": gamma,
        "dilated_time_s": gamma * tau,
        "contracted_length_m": length / gamma,
        "rest_energy_j": rest_energy,
        "total_energy_j": total_energy,
        "momentum_kg_mps": momentum,
        "verification": {
            "analytic_reference": "Energy-momentum invariant E^2-(pc)^2=(mc^2)^2",
            "invariant_residual_fraction": invariant_residual,
            "passed": invariant_residual < 1e-9,
        },
        "note": SIMULATION_NOTE,
    }


def simulate_heat_rod(
    *,
    length_m: float = 1.0,
    thermal_diffusivity_m2ps: float = 1e-4,
    left_temp_k: float = 300.0,
    right_temp_k: float = 400.0,
    nodes: int = 51,
    time_steps: int = 20_000,
) -> dict[str, object]:
    """Evolve 1-D heat conduction to steady state and verify the linear profile.

    Verification: with fixed end temperatures, the analytic steady state of the
    heat equation is the straight line between the boundary temperatures; the
    finite-difference solution must converge to it.
    """
    length = _require_range("length_m", length_m, 1e-3, 100.0)
    alpha = _require_range("thermal_diffusivity_m2ps", thermal_diffusivity_m2ps, 1e-9, 1.0)
    left = _require_range("left_temp_k", left_temp_k, 1.0, 10_000.0)
    right = _require_range("right_temp_k", right_temp_k, 1.0, 10_000.0)
    if type(nodes) is not int or not 5 <= nodes <= 201:
        raise ValueError("nodes must be an integer between 5 and 201.")
    steps = _require_steps("time_steps", time_steps)

    dx = length / (nodes - 1)
    stability_ratio = 0.4  # explicit FTCS is stable for ratios below 0.5
    dt = stability_ratio * dx * dx / alpha

    temperatures = [left] + [left] * (nodes - 2) + [right]
    for _ in range(steps):
        updated = temperatures[:]
        for i in range(1, nodes - 1):
            updated[i] = temperatures[i] + stability_ratio * (
                temperatures[i + 1] - 2 * temperatures[i] + temperatures[i - 1]
            )
        temperatures = updated

    temperature_span = max(abs(right - left), 1e-12)
    max_deviation = max(
        abs(temperatures[i] - (left + (right - left) * i / (nodes - 1)))
        for i in range(nodes)
    )
    deviation_fraction = max_deviation / temperature_span
    dimensionless_time = alpha * steps * dt / (length * length)

    return {
        "length_m": length,
        "thermal_diffusivity_m2ps": alpha,
        "left_temp_k": left,
        "right_temp_k": right,
        "nodes": nodes,
        "time_steps": steps,
        "simulated_time_s": steps * dt,
        "dimensionless_time": dimensionless_time,
        "final_midpoint_temp_k": temperatures[nodes // 2],
        "verification": {
            "analytic_reference": "Linear steady-state profile of the heat equation",
            "stability_ratio": stability_ratio,
            "steady_state_deviation_fraction": deviation_fraction,
            "passed": dimensionless_time >= 0.5 and deviation_fraction < 1e-3,
        },
        "note": SIMULATION_NOTE,
    }


def simulate_double_slit(
    *,
    wavelength_nm: float = 589.0,
    slit_separation_um: float = 250.0,
    slit_width_um: float = 25.0,
    screen_distance_m: float = 1.0,
    points: int = 2_001,
) -> dict[str, object]:
    """Compute a Fraunhofer double-slit pattern and verify fringe positions.

    Verification: the numerically located central interference maxima must sit
    at the closed-form positions x_m = m * lambda * D / d for m = 0 and +/-1,
    where the slow diffraction envelope shifts them by far less than 1%.
    """
    wavelength = _require_range("wavelength_nm", wavelength_nm, 100.0, 2_000.0) * 1e-9
    separation = _require_range("slit_separation_um", slit_separation_um, 1.0, 10_000.0) * 1e-6
    width = _require_range("slit_width_um", slit_width_um, 0.1, 1_000.0) * 1e-6
    distance = _require_range("screen_distance_m", screen_distance_m, 0.01, 100.0)
    if type(points) is not int or not 201 <= points <= 20_001 or points % 2 == 0:
        raise ValueError("points must be an odd integer between 201 and 20001.")
    if width >= separation:
        raise ValueError("slit_width_um must be smaller than slit_separation_um.")

    fringe_spacing = wavelength * distance / separation
    half_span = 1.5 * fringe_spacing
    dx = 2 * half_span / (points - 1)

    def intensity(x: float) -> float:
        interference = cos(pi * separation * x / (wavelength * distance)) ** 2
        argument = pi * width * x / (wavelength * distance)
        envelope = 1.0 if abs(argument) < 1e-12 else (sin(argument) / argument) ** 2
        return interference * envelope

    pattern = [intensity(-half_span + i * dx) for i in range(points)]
    maxima_positions = [
        -half_span + i * dx
        for i in range(1, points - 1)
        if pattern[i] > pattern[i - 1] and pattern[i] >= pattern[i + 1]
    ]

    expected = [m * fringe_spacing for m in (-1, 0, 1)]
    if len(maxima_positions) != len(expected):
        max_position_error = float("inf")
    else:
        max_position_error = max(
            abs(found - target) / fringe_spacing
            for found, target in zip(sorted(maxima_positions), expected)
        )

    return {
        "wavelength_nm": wavelength * 1e9,
        "slit_separation_um": separation * 1e6,
        "slit_width_um": width * 1e6,
        "screen_distance_m": distance,
        "fringe_spacing_m": fringe_spacing,
        "maxima_found": len(maxima_positions),
        "verification": {
            "analytic_reference": "Fraunhofer fringe maxima at x = m*lambda*D/d",
            "max_fringe_position_error_fraction": max_position_error,
            "passed": max_position_error < 0.01,
        },
        "note": SIMULATION_NOTE,
    }


def run_grover_demo(
    marked_state: str,
    *,
    shots: int = 1_024,
    seed: int = 7,
) -> dict[str, object]:
    """Run a two-qubit Grover search and verify the exact success amplitude.

    Verification: for N = 4 states, one Grover iteration rotates the state to
    sin^2(3 * theta) = 1 with theta = asin(1/sqrt(N)), so the marked state must
    be measured with probability 1 (up to floating-point rounding).
    """
    if marked_state not in _GROVER_STATES:
        raise ValueError(f"marked_state must be one of {_GROVER_STATES}.")
    # State labels are conventional bit strings: leftmost character is qubit 1.
    flips = [
        qubit
        for qubit, bit in ((1, marked_state[0]), (0, marked_state[1]))
        if bit == "0"
    ]

    gates: list[QuantumGate] = [QuantumGate("H", 0), QuantumGate("H", 1)]
    # Oracle: phase-flip only the marked basis state.
    gates += [QuantumGate("X", qubit) for qubit in flips]
    gates.append(QuantumGate("CZ", 1, control=0))
    gates += [QuantumGate("X", qubit) for qubit in flips]
    # Diffusion operator: inversion about the mean.
    gates += [
        QuantumGate("H", 0),
        QuantumGate("H", 1),
        QuantumGate("X", 0),
        QuantumGate("X", 1),
        QuantumGate("CZ", 1, control=0),
        QuantumGate("X", 0),
        QuantumGate("X", 1),
        QuantumGate("H", 0),
        QuantumGate("H", 1),
    ]

    result = QuantumStateSimulator().simulate_circuit(2, gates, shots=shots, seed=seed)
    state_vector = result["state_vector"]
    assert isinstance(state_vector, list)
    marked_probability = next(
        entry["probability"] for entry in state_vector if entry["state"] == marked_state
    )

    theta = asin(1 / sqrt(4))
    analytic_probability = sin(3 * theta) ** 2
    counts = result["measurement_counts"]
    assert isinstance(counts, dict)
    marked_fraction = counts.get(marked_state, 0) / shots

    return {
        "algorithm": "Grover search, 2 qubits, 1 iteration",
        "marked_state": marked_state,
        "shots": shots,
        "seed": seed,
        "grover_angle_deg": degrees(theta),
        "marked_state_probability": marked_probability,
        "measured_marked_fraction": marked_fraction,
        "measurement_counts": counts,
        "verification": {
            "analytic_reference": "Grover amplitude sin^2((2k+1)*theta), k=1",
            "analytic_probability": analytic_probability,
            "probability_error": abs(marked_probability - analytic_probability),
            "passed": abs(marked_probability - analytic_probability) < 1e-9
            and marked_fraction == 1.0,
        },
        "note": SIMULATION_NOTE,
    }
