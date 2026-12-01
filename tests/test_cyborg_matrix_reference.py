import json

import pytest

from aether_engine.cyborg_reference import (
    CyborgTelemetry,
    cyborg_matrix_status,
    engage_physical_comms,
    preview_frame,
)
from cyborg_matrix_bridge import CyborgHardwareBridge


def test_cyborg_reference_serializes_only_locked_safe_frame():
    frame = CyborgTelemetry(
        "2026-11-28T20:00:00+00:00", 15.5, -45.0, True
    )

    payload = json.loads(preview_frame(frame))

    assert payload["scope"] == "REFERENCE_ONLY_NO_SERIAL_OR_PHYSICAL_ACTUATION"
    assert payload["pan"] == 15.5
    assert payload["tilt"] == -45.0
    assert payload["network_or_serial_opened"] is False
    assert payload["actuation_performed"] is False


def test_cyborg_reference_rejects_unsafe_and_invalid_frames():
    with pytest.raises(ValueError, match="safety_lock"):
        CyborgTelemetry("2026-11-28T20:00:00+00:00", 0.0, 0.0, False).validate()
    with pytest.raises(ValueError, match="target_pan"):
        CyborgTelemetry("2026-11-28T20:00:00+00:00", 181.0, 0.0, True).validate()
    with pytest.raises(ValueError, match="ISO"):
        CyborgTelemetry("not-a-date", 0.0, 0.0, True).validate()


def test_cyborg_physical_adapter_is_fail_closed():
    with pytest.raises(RuntimeError, match="disabled"):
        engage_physical_comms()
    bridge = CyborgHardwareBridge()
    with pytest.raises(RuntimeError, match="disabled"):
        bridge.engage_comms()

    status = bridge.status()
    assert status == cyborg_matrix_status()
    assert status["physical_actuation"] == "BLOCKED"
    assert status["serial_access"] == "BLOCKED"
