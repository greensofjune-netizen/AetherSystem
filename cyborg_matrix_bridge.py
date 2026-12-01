"""Compatibility facade for Darma's bounded Cyborg Matrix reference."""

import json

from aether_engine.cyborg_reference import (
    CyborgTelemetry,
    cyborg_matrix_status,
    engage_physical_comms,
    preview_frame,
)


class CyborgHardwareBridge:
    def __init__(self, port: str | None = None, baudrate: int | None = None):
        self.port = port
        self.baudrate = baudrate
        self.serial_link = None

    def engage_comms(self):
        engage_physical_comms()

    def sync_kinetics(self, telemetry: CyborgTelemetry):
        return preview_frame(telemetry)

    def status(self):
        return cyborg_matrix_status()


if __name__ == "__main__":
    bridge = CyborgHardwareBridge()
    from aether_engine.cyborg_reference import example_frame

    print(json.dumps(bridge.status(), sort_keys=True))
    print(bridge.sync_kinetics(example_frame()))
