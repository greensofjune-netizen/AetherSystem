"""Read-only, bounded local security observations."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone


def defender_snapshot() -> dict[str, object]:
    result: dict[str, object] = {
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "platform": platform.system(),
        "status": "unavailable",
        "antivirusEnabled": None,
        "realTimeProtectionEnabled": None,
        "recentDetectionsStatus": "unavailable",
        "recentDetections30Days": None,
        "actionsExecuted": False,
        "limitations": [
            "On-demand snapshot only; continuous monitoring is not enabled.",
            "Detection history may be incomplete and does not prove the device is clean.",
        ],
    }
    if result["platform"] != "Windows":
        result["status"] = "unsupported_platform"
        return result
    executable = shutil.which("powershell.exe")
    if not executable:
        return result
    script = (
        "$ErrorActionPreference='Stop'; $out = @{}; "
        "try { $status = Get-MpComputerStatus; "
        "$out.antivirusEnabled = $status.AntivirusEnabled; "
        "$out.realTimeProtectionEnabled = $status.RealTimeProtectionEnabled; "
        "$out.status = 'available' } catch { $out.status = 'unavailable' }; "
        "try { $since = (Get-Date).AddDays(-30); "
        "$out.recentDetections30Days = @(Get-MpThreatDetection | "
        "Where-Object { $_.InitialDetectionTime -ge $since }).Count; "
        "$out.recentDetectionsStatus = 'available' "
        "} catch { $out.recentDetectionsStatus = 'unavailable' }; "
        "ConvertTo-Json -InputObject $out -Compress"
    )
    try:
        completed = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=20, check=False,
        )
        if completed.returncode != 0:
            return result
        data = json.loads(completed.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return result
    if not isinstance(data, dict):
        return result
    if data.get("status") == "available":
        result["status"] = "available"
        for key in ("antivirusEnabled", "realTimeProtectionEnabled"):
            if isinstance(data.get(key), bool):
                result[key] = data[key]
    count = data.get("recentDetections30Days")
    if data.get("recentDetectionsStatus") == "available" and type(count) is int and count >= 0:
        result["recentDetectionsStatus"] = "available"
        result["recentDetections30Days"] = count
    return result