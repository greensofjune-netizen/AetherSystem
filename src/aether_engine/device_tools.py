"""Bounded local device inventory and sharing capability status."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone


def _hotspot_state(executable: str) -> str:
    script = (
        "[void][Windows.Networking.Connectivity.NetworkInformation, Windows, ContentType=WindowsRuntime]; "
        "[void][Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows, ContentType=WindowsRuntime]; "
        "$profile = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile(); "
        "if ($null -eq $profile) { 'unknown' } else { "
        "$manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($profile); "
        "$manager.TetheringOperationalState.ToString() }"
    )
    try:
        completed = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=20, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"
    state = completed.stdout.strip().lower()
    return state if completed.returncode == 0 and state in {"on", "off", "intransition", "unknown"} else "unavailable"


def device_inventory() -> dict[str, object]:
    system = platform.system()
    result: dict[str, object] = {
        "platform": system,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "devices": [],
        "airdrop": "unsupported_on_windows" if system == "Windows" else "not_configured",
        "crossPlatformSharing": "not_configured",
        "hotspot": "not_inspected",
        "actionsExecuted": False,
    }
    if system != "Windows":
        result["inventoryStatus"] = "unsupported_platform"
        return result
    executable = shutil.which("powershell.exe")
    if not executable:
        result["inventoryStatus"] = "unavailable"
        return result
    result["hotspot"] = _hotspot_state(executable)
    script = (
        "$ErrorActionPreference='Stop'; "
        "$devices = @(Get-PnpDevice -PresentOnly | "
        "Where-Object { $_.Class -in @('USB','Net','Bluetooth') } | "
        "Select-Object -First 100 Class,FriendlyName,Status); "
        "ConvertTo-Json -InputObject $devices -Depth 3 -Compress"
    )
    try:
        completed = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=20, check=False,
        )
        if completed.returncode != 0:
            result["inventoryStatus"] = "unavailable"
            return result
        devices = json.loads(completed.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        result["inventoryStatus"] = "unavailable"
        return result
    if not isinstance(devices, list):
        result["inventoryStatus"] = "unavailable"
        return result
    result["devices"] = [
        {"category": item.get("Class"), "name": item.get("FriendlyName"), "status": item.get("Status")}
        for item in devices if isinstance(item, dict)
    ]
    result["inventoryStatus"] = "available"
    return result