"""Reference-only ROS 2 trajectory construction; never publishes automatically."""

from __future__ import annotations

import json
import math
from typing import Any, Sequence

JOINT_NAMES = (
    "joint_1",
    "joint_2",
    "joint_3",
    "joint_4",
    "joint_5",
    "joint_6",
)


def validate_joint_target(
    positions_rad: Sequence[float], duration_sec: int
) -> tuple[tuple[float, ...], int]:
    if (
        not isinstance(positions_rad, (list, tuple))
        or len(positions_rad) != len(JOINT_NAMES)
        or any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in positions_rad
        )
    ):
        raise ValueError("positions_rad must contain six finite numeric values.")
    if type(duration_sec) is not int or duration_sec < 1 or duration_sec > 60:
        raise ValueError("duration_sec must be an integer from 1 through 60.")
    return tuple(float(value) for value in positions_rad), duration_sec


def trajectory_preview(
    positions_rad: Sequence[float], duration_sec: int = 1
) -> dict[str, Any]:
    positions, duration = validate_joint_target(positions_rad, duration_sec)
    return {
        "scope": "REFERENCE_ONLY_NO_ROS2_PUBLISH",
        "topic": "/joint_trajectory_controller/joint_trajectory",
        "joint_names": list(JOINT_NAMES),
        "points": [
            {
                "positions": list(positions),
                "time_from_start": {"sec": duration, "nanosec": 0},
            }
        ],
        "published": False,
    }


def publish_after_external_approval(*args: object, **kwargs: object) -> None:
    """Fail closed until a robot-specific, interlock-verified adapter exists."""
    raise RuntimeError(
        "ROS 2 publishing is disabled. Provide a robot-specific safety adapter, "
        "verified interlocks, and action-specific human approval."
    )


def main() -> int:
    preview = trajectory_preview(
        [0.0, -0.785, 1.57, 0.0, 0.785, 0.0], duration_sec=2
    )
    print(json.dumps(preview, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
