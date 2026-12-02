"""Bounded QED calculations verified against closed forms and measurement.

Two quantum-electrodynamics flagships in the engine's test-prove-verify
style. The electron g-factor evaluates the universal perturbative QED series
and compares it with the measured electron anomaly -- the most precisely
verified prediction in physics. Compton scattering integrates the
Klein-Nishina differential cross-section numerically and proves it against
the closed-form total and the Thomson limit. Pure mathematics on published
constants; nothing here measures hardware or performs an experiment.
"""

from __future__ import annotations

from math import cos, isfinite, log, pi, sin
from typing import Any

FINE_STRUCTURE_ALPHA = 7.297_352_5643e-3  # CODATA 2022
ELECTRON_ANOMALY_MEASURED = 1.159_652_180_59e-3  # Fan et al. 2023 (g/2 - 1)
ELECTRON_MASS_KEV = 510.998_950_69  # CODATA 2022, m_e c^2
CLASSICAL_ELECTRON_RADIUS_M = 2.817_940_3205e-15  # CODATA 2022
THOMSON_CROSS_SECTION_M2 = 8 * pi / 3 * CLASSICAL_ELECTRON_RADIUS_M**2

# Universal (mass-independent) QED series coefficients for a_e in powers of
# (alpha/pi): Schwinger's exact 1/2, then the 2-5 loop values from the
# literature. The 5-loop term is numerical.
_SERIES_COEFFICIENTS = (
    0.5,
    -0.328478965579193,
    1.181241456587,
    -1.912245764926,
    6.737,
)
_LOOP_TOLERANCES = {1: 1e-5, 2: 1e-7, 3: 1e-9, 4: 1e-11, 5: 1e-11}

QED_NOTE = (
    "Mathematical evaluation of published QED formulas and constants; "
    "not a physical measurement."
)


def electron_g_factor(loops: int = 5) -> dict[str, Any]:
    """Evaluate the universal QED series for a_e and verify against experiment.

    Verification: the series value must agree with the measured electron
    anomaly within the documented tolerance for the chosen loop order. The
    small residual floor (~5e-12) is real physics this bounded series
    excludes: mass-dependent QED, hadronic, and electroweak contributions.
    """
    if type(loops) is not int or not 1 <= loops <= len(_SERIES_COEFFICIENTS):
        raise ValueError(
            f"loops must be an integer between 1 and {len(_SERIES_COEFFICIENTS)}."
        )

    expansion_parameter = FINE_STRUCTURE_ALPHA / pi
    terms = [
        coefficient * expansion_parameter ** order
        for order, coefficient in enumerate(_SERIES_COEFFICIENTS[:loops], start=1)
    ]
    anomaly = sum(terms)
    residual = abs(anomaly - ELECTRON_ANOMALY_MEASURED)
    tolerance = _LOOP_TOLERANCES[loops]

    return {
        "loops": loops,
        "fine_structure_alpha": FINE_STRUCTURE_ALPHA,
        "series_terms": terms,
        "anomaly_a_e": anomaly,
        "g_factor": 2.0 * (1.0 + anomaly),
        "measured_anomaly_a_e": ELECTRON_ANOMALY_MEASURED,
        "verification": {
            "analytic_reference": (
                "Universal perturbative QED series versus the measured "
                "electron anomaly (CODATA 2022 constants; Fan et al. 2023)."
            ),
            "residual": residual,
            "tolerance": tolerance,
            "passed": residual < tolerance,
            "excluded_contributions": (
                "Mass-dependent QED, hadronic, and electroweak terms "
                "(together ~5e-12) are outside this bounded series and set "
                "the residual floor at five loops."
            ),
        },
        "note": QED_NOTE,
    }


def _klein_nishina_total(x: float) -> float:
    return THOMSON_CROSS_SECTION_M2 * 0.75 * (
        (1 + x) / x**3 * (2 * x * (1 + x) / (1 + 2 * x) - log(1 + 2 * x))
        + log(1 + 2 * x) / (2 * x)
        - (1 + 3 * x) / (1 + 2 * x) ** 2
    )


def compton_cross_section(
    photon_energy_kev: float = ELECTRON_MASS_KEV,
    *,
    integration_steps: int = 2_000,
) -> dict[str, Any]:
    """Integrate Klein-Nishina scattering and verify the closed-form total.

    Verification: Simpson integration of the unpolarized differential
    cross-section over all angles must match the closed-form total, and the
    total must respect the Thomson limit (approaching sigma_T at low energy
    and never exceeding it).
    """
    if (
        isinstance(photon_energy_kev, bool)
        or not isinstance(photon_energy_kev, (int, float))
        or not isfinite(photon_energy_kev)
        or not 0.1 <= float(photon_energy_kev) <= 1e6
    ):
        raise ValueError("photon_energy_kev must be between 0.1 and 1e6.")
    if (
        type(integration_steps) is not int
        or not 200 <= integration_steps <= 20_000
        or integration_steps % 2
    ):
        raise ValueError(
            "integration_steps must be an even integer between 200 and 20000."
        )

    energy = float(photon_energy_kev)
    x = energy / ELECTRON_MASS_KEV
    closed_form = _klein_nishina_total(x)

    def integrand(theta: float) -> float:
        epsilon = 1.0 / (1.0 + x * (1.0 - cos(theta)))
        differential = (
            CLASSICAL_ELECTRON_RADIUS_M**2 / 2
        ) * epsilon**2 * (epsilon + 1.0 / epsilon - sin(theta) ** 2)
        return differential * 2 * pi * sin(theta)

    step = pi / integration_steps
    accumulated = integrand(0.0) + integrand(pi)
    for index in range(1, integration_steps):
        accumulated += (4 if index % 2 else 2) * integrand(index * step)
    integrated = accumulated * step / 3

    integration_error = abs(integrated - closed_form) / closed_form
    thomson_ratio = closed_form / THOMSON_CROSS_SECTION_M2

    return {
        "photon_energy_kev": energy,
        "x_energy_over_electron_mass": x,
        "total_cross_section_m2": closed_form,
        "integrated_cross_section_m2": integrated,
        "thomson_cross_section_m2": THOMSON_CROSS_SECTION_M2,
        "thomson_ratio": thomson_ratio,
        "integration_steps": integration_steps,
        "verification": {
            "analytic_reference": (
                "Klein-Nishina closed-form total cross-section and the "
                "Thomson low-energy limit."
            ),
            "integration_error_fraction": integration_error,
            "respects_thomson_limit": thomson_ratio <= 1.0 + 1e-9,
            "passed": integration_error < 1e-4 and thomson_ratio <= 1.0 + 1e-9,
        },
        "note": QED_NOTE,
    }
