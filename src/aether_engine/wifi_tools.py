"""Fail-closed Windows Wi-Fi inventory and approval policy."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class WiFiAction:
    id: str
    label: str
    mode: str


WIFI_ACTIONS = (
    WiFiAction("inventory", "Inventory Wi-Fi adapters and connection state", "read-only"),
    WiFiAction("scan", "Scan visible networks", "explicit-scope"),
    WiFiAction("connect", "Connect to a named Wi-Fi network", "human-approved"),
    WiFiAction("hotspot", "Start or change a mobile hotspot", "human-approved"),
    WiFiAction("credentials", "Read or change Wi-Fi credentials", "blocked-secret-access"),
)


def _parse_interface(output: str) -> list[dict[str, object]]:
    interfaces: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    for raw in output.splitlines():
        line = raw.strip()
        if line.startswith("Name") and " : " in line:
            if current:
                interfaces.append(current)
            current = {"name": line.split(" : ", 1)[1].strip()}
            continue
        if current is None or " : " not in line:
            continue
        key, value = (part.strip() for part in line.split(" : ", 1))
        key_map = {
            "Description": "description",
            "State": "state",
            "SSID": "ssid",
            "Band": "band",
            "Channel": "channel",
            "Radio type": "radioType",
            "Authentication": "authentication",
            "Cipher": "cipher",
            "Receive rate (Mbps)": "receiveMbps",
            "Transmit rate (Mbps)": "transmitMbps",
            "Signal": "signal",
        }
        mapped = key_map.get(key)
        if mapped:
            current[mapped] = value
    if current:
        interfaces.append(current)
    return interfaces


def wifi_status() -> dict[str, object]:
    """Return non-secret Windows Wi-Fi state; never exposes credentials or device identity."""
    netsh = shutil.which("netsh.exe")
    if netsh is None:
        return {
            "available": False,
            "platform": "non-windows",
            "capturedAt": datetime.now(timezone.utc).isoformat(),
            "interfaces": [],
            "error": "Windows netsh is unavailable.",
        }
    try:
        result = subprocess.run(
            [netsh, "wlan", "show", "interfaces"],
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
            "interfaces": [],
            "error": str(error)[:1000],
        }
    if result.returncode != 0:
        return {
            "available": False,
            "platform": "windows",
            "capturedAt": datetime.now(timezone.utc).isoformat(),
            "interfaces": [],
            "error": (result.stderr or result.stdout).strip()[:1000],
        }

    interfaces = _parse_interface(result.stdout)
    for interface in interfaces:
        for key in ("ssid",):
            value = interface.get(key)
            if isinstance(value, str) and len(value) > 80:
                interface[key] = value[:80]
    return {
        "available": True,
        "platform": "windows",
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "interfaces": interfaces,
        "credentialsIncluded": False,
        "actionsExecuted": False,
    }


def wifi_action_policy(action: str) -> dict[str, object]:
    policy = {item.id: item for item in WIFI_ACTIONS}
    item = policy.get(action)
    if item is None:
        return {"action": action, "allowed": False, "status": "BLOCKED", "reason": "Unknown Wi-Fi capability."}
    if item.mode == "read-only":
        return {"action": action, "allowed": True, "status": "ALLOWED", "reason": "Read-only Wi-Fi inventory."}
    if item.mode == "explicit-scope":
        return {"action": action, "allowed": False, "status": "REQUIRES_USER_SCOPE", "reason": "Visible-network scanning requires explicit one-time scope."}
    if item.mode == "blocked-secret-access":
        return {"action": action, "allowed": False, "status": "BLOCKED", "reason": "Credential access is not exposed to Darma or R&D."}
    return {"action": action, "allowed": False, "status": "REQUIRES_HUMAN_APPROVAL", "reason": "Wi-Fi connection or hotspot changes require device-specific approval."}
