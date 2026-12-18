"""Fail-closed Windows Bluetooth inventory and approval policy."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class BluetoothAction:
    id: str
    label: str
    mode: str


BLUETOOTH_ACTIONS = (
    BluetoothAction("inventory", "Inventory Bluetooth adapters and paired devices", "read-only"),
    BluetoothAction("discover", "Discover nearby devices", "explicit-scan"),
    BluetoothAction("pair", "Pair one named device", "human-approved"),
    BluetoothAction("connect", "Connect one named device", "human-approved"),
)


def bluetooth_status() -> dict[str, object]:
    """Return bounded Windows Bluetooth status without pairing or connecting."""
    power_shell = shutil.which("powershell.exe")
    if power_shell is None:
        return {
            "available": False,
            "platform": "non-windows",
            "capturedAt": datetime.now(timezone.utc).isoformat(),
            "devices": [],
            "error": "PowerShell is unavailable.",
        }

    script = (
        "$ErrorActionPreference='Stop';"
        "$bth=Get-Service bthserv -ErrorAction SilentlyContinue;"
        "$devices=Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
        "Select-Object FriendlyName,InstanceId,Status,PresentOnly;"
        "$object=[ordered]@{"
        "bthservStatus=if($bth){$bth.Status.ToString()}else{'Missing'};"
        "devices=@($devices | ForEach-Object {[ordered]@{friendlyName=$_.FriendlyName;instanceId=$_.InstanceId;status=$_.Status.ToString();present=$_.PresentOnly}});"
        "}; $object | ConvertTo-Json -Depth 4 -Compress"
    )
    try:
        result = subprocess.run(
            [power_shell, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {
            "available": False,
            "platform": "windows",
            "capturedAt": datetime.now(timezone.utc).isoformat(),
            "devices": [],
            "error": str(error)[:1000],
        }

    if result.returncode != 0:
        return {
            "available": False,
            "platform": "windows",
            "capturedAt": datetime.now(timezone.utc).isoformat(),
            "devices": [],
            "error": (result.stderr or result.stdout).strip()[:1000],
        }

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        payload = {"bthservStatus": "Unknown", "devices": []}

    devices = payload.get("devices", []) if isinstance(payload, dict) else []
    if isinstance(devices, dict):
        devices = [devices]
    return {
        "available": True,
        "platform": "windows",
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "bthservStatus": payload.get("bthservStatus", "Unknown") if isinstance(payload, dict) else "Unknown",
        "devices": devices,
        "actionsExecuted": False,
    }


def bluetooth_action_policy(action: str) -> dict[str, object]:
    policy = {item.id: item for item in BLUETOOTH_ACTIONS}
    item = policy.get(action)
    if item is None:
        return {"action": action, "allowed": False, "status": "BLOCKED", "reason": "Unknown Bluetooth capability."}
    if item.mode == "read-only":
        return {"action": action, "allowed": True, "status": "ALLOWED", "reason": "Read-only Bluetooth inventory."}
    if item.mode == "explicit-scan":
        return {"action": action, "allowed": False, "status": "REQUIRES_USER_SCOPE", "reason": "Device discovery requires an explicit one-time scan approval."}
    return {"action": action, "allowed": False, "status": "REQUIRES_HUMAN_APPROVAL", "reason": "Pairing or connecting requires device-specific human approval."}
