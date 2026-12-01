"""Validate the six-value FANUC-style reference frame without controller I/O."""

from __future__ import annotations

import math
from typing import Sequence

AXIS_NAMES = ("X", "Y", "Z", "W", "P", "R")


def validate_frame(values: Sequence[float]) -> tuple[float, ...]:
    if (
        not isinstance(values, (list, tuple))
        or len(values) != len(AXIS_NAMES)
        or any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in values
        )
    ):
        raise ValueError("FANUC frame must contain six finite numeric values.")
    return tuple(float(value) for value in values)


def encode_space_delimited(values: Sequence[float]) -> str:
    frame = validate_frame(values)
    return " ".join(f"{value:.3f}" for value in frame)


def controller_preview(values: Sequence[float]) -> dict[str, object]:
    frame = validate_frame(values)
    return {
        "scope": "REFERENCE_ONLY_NO_FANUC_IO_OR_MOTION",
        "frame": dict(zip(AXIS_NAMES, frame, strict=True)),
        "payload": encode_space_delimited(frame),
        "socket_opened": False,
        "position_register_written": False,
        "handshake_triggered": False,
        "motion_executed": False,
    }
