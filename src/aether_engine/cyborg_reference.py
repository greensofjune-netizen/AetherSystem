"""Bounded Cyborg Matrix reference frames; no serial or physical actuation."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class CyborgTelemetry:
    timestamp_utc: str
    target_pan: float
    target_tilt: float
    safety_lock: bool

    def validate(self) -> "CyborgTelemetry":
        if not isinstance(self.timestamp_utc, str):
            raise ValueError("timestamp_utc must be text.")
        try:
            observed = datetime.fromisoformat(self.timestamp_utc.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("timestamp_utc must be an ISO timestamp.") from error
        if observed.tzinfo is None:
            raise ValueError("timestamp_utc must include a timezone.")
        for name, value, bound in (
            ("target_pan", self.target_pan, 180.0),
            ("target_tilt", self.target_tilt, 90.0),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or abs(value) > bound
            ):
                raise ValueError(
                    f"{name} must be finite and between {-bound} and {bound}."
                )
        if type(self.safety_lock) is not bool or not self.safety_lock:
            raise ValueError("Cyborg reference frames require safety_lock=True.")
        return self

    def as_reference_frame(self) -> dict[str, object]:
        frame = self.validate()
        return {
            "scope": "REFERENCE_ONLY_NO_SERIAL_OR_PHYSICAL_ACTUATION",
            "utc": frame.timestamp_utc,
            "pan": round(frame.target_pan, 2),
            "tilt": round(frame.target_tilt, 2),
            "safe": 1,
            "network_or_serial_opened": False,
            "actuation_performed": False,
        }


def preview_frame(telemetry: CyborgTelemetry) -> str:
    return json.dumps(
        telemetry.as_reference_frame(),
        sort_keys=True,
        separators=(",", ":"),
    )


def cyborg_matrix_status() -> dict[str, object]:
    return {
        "integration": "DARMA_MATRIX_ARISTOTLE_READ_ONLY",
        "status": "REFERENCE_ONLY",
        "physical_actuation": "BLOCKED",
        "serial_access": "BLOCKED",
        "required_capability": "device-specific interlocks and explicit approval",
    }


def engage_physical_comms(*args: object, **kwargs: object) -> None:
    raise RuntimeError(
        "Physical Cyborg communication is disabled. Use a device-specific "
        "adapter with verified interlocks and action-specific approval."
    )


def example_frame() -> CyborgTelemetry:
    return CyborgTelemetry(
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        target_pan=0.0,
        target_tilt=0.0,
        safety_lock=True,
    )
