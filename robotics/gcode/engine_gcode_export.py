"""Machine-review-gated, no-overwrite RS-274 reference exporter."""

from __future__ import annotations

import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class MachineProfile:
    name: str
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    z_range: tuple[float, float]
    max_feedrate_mm_min: float
    safe_clearance_z_mm: float
    six_axis: bool = False
    end_command: str = "M30"

    def __post_init__(self) -> None:
        for axis, bounds in (
            ("x", self.x_range),
            ("y", self.y_range),
            ("z", self.z_range),
        ):
            if (
                not isinstance(bounds, tuple)
                or len(bounds) != 2
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in bounds
                )
                or bounds[0] > bounds[1]
            ):
                raise ValueError(f"{axis}_range must be finite ordered bounds.")
        if (
            not math.isfinite(self.max_feedrate_mm_min)
            or self.max_feedrate_mm_min <= 0
            or not math.isfinite(self.safe_clearance_z_mm)
            or not self.z_range[0] <= self.safe_clearance_z_mm <= self.z_range[1]
            or self.end_command not in {"M30"}
        ):
            raise ValueError("Machine profile limits are invalid.")

    @classmethod
    def from_json(cls, path: str | Path) -> "MachineProfile":
        source = Path(path).expanduser()
        if source.is_symlink() or not source.is_file():
            raise ValueError("Machine profile is missing or is a symlink.")
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("Machine profile could not be read.") from error
        if not isinstance(payload, dict) or set(payload) != {
            "name",
            "x_range",
            "y_range",
            "z_range",
            "max_feedrate_mm_min",
            "safe_clearance_z_mm",
            "six_axis",
            "end_command",
        }:
            raise ValueError("Machine profile schema is invalid.")
        for axis in ("x_range", "y_range", "z_range"):
            if not isinstance(payload[axis], list) or len(payload[axis]) != 2:
                raise ValueError("Machine range must contain two limits.")
            payload[axis] = tuple(payload[axis])
        return cls(**payload)


def validate_frames(
    frames: Sequence[Sequence[float]], profile: MachineProfile
) -> list[tuple[float, ...]]:
    if not isinstance(frames, (list, tuple)) or not frames:
        raise ValueError("At least one six-value frame is required.")
    validated: list[tuple[float, ...]] = []
    for index, frame in enumerate(frames):
        if (
            not isinstance(frame, (list, tuple))
            or len(frame) != 6
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in frame
            )
        ):
            raise ValueError(f"Frame {index} must contain six finite values.")
        x, y, z, rx, ry, rz = map(float, frame)
        if not profile.x_range[0] <= x <= profile.x_range[1]:
            raise ValueError(f"Frame {index} X is outside the machine profile.")
        if not profile.y_range[0] <= y <= profile.y_range[1]:
            raise ValueError(f"Frame {index} Y is outside the machine profile.")
        if not profile.z_range[0] <= z <= profile.z_range[1]:
            raise ValueError(f"Frame {index} Z is outside the machine profile.")
        if not profile.six_axis and any((rx, ry, rz)):
            raise ValueError("Rotary axes require a verified six-axis profile.")
        validated.append((x, y, z, rx, ry, rz))
    return validated


def build_gcode(
    frames: Sequence[Sequence[float]],
    profile: MachineProfile,
    *,
    velocity_mm_s: float,
    human_reviewed_profile: bool,
) -> str:
    if human_reviewed_profile is not True:
        raise ValueError("Explicit review of the exact machine profile is required.")
    if (
        isinstance(velocity_mm_s, bool)
        or not isinstance(velocity_mm_s, (int, float))
        or not math.isfinite(velocity_mm_s)
        or velocity_mm_s <= 0
    ):
        raise ValueError("velocity_mm_s must be a positive finite number.")
    feedrate = float(velocity_mm_s) * 60.0
    if feedrate > profile.max_feedrate_mm_min:
        raise ValueError("Requested feed rate exceeds the machine profile.")
    validated = validate_frames(frames, profile)
    lines = [
        "; Reference export only - operator and machine validation required",
        f"; profile={profile.name}",
        "; No spindle, heater, extrusion, cutting, or tool-enable command included",
        "G21",
        "G90",
        "G17",
        f"G0 Z{profile.safe_clearance_z_mm:.3f} F{feedrate:.1f}",
    ]
    for x, y, z, rx, ry, rz in validated:
        rotary = f" A{rx:.3f} B{ry:.3f} C{rz:.3f}" if profile.six_axis else ""
        lines.append(
            f"G1 X{x:.3f} Y{y:.3f} Z{z:.3f}{rotary} F{feedrate:.1f}"
        )
    lines.append(profile.end_command)
    return "\n".join(lines) + "\n"


def export_gcode_file(
    filepath: str | Path,
    frames: Sequence[Sequence[float]],
    profile: MachineProfile,
    *,
    velocity_mm_s: float,
    human_reviewed_profile: bool,
) -> Path:
    destination = Path(filepath).expanduser()
    if destination.is_symlink() or destination.exists():
        raise FileExistsError(f"Refusing to overwrite G-code output: {destination}")
    content = build_gcode(
        frames,
        profile,
        velocity_mm_s=velocity_mm_s,
        human_reviewed_profile=human_reviewed_profile,
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.parent.is_symlink():
        raise ValueError("G-code destination directory cannot be a symlink.")
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{destination.name}.", dir=destination.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, destination)
    finally:
        Path(temporary).unlink(missing_ok=True)
    destination.chmod(0o600)
    return destination


def stream_to_cnc(*args: object, **kwargs: object) -> None:
    raise RuntimeError(
        "Live serial/CNC streaming is disabled. Export and independently review "
        "G-code, then use the machine's approved operator interface."
    )
