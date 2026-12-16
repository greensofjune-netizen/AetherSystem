"""Read-only overview of implemented, gated, and unavailable system actions."""

from __future__ import annotations

from typing import Any

from .bluetooth_tools import BLUETOOTH_ACTIONS, bluetooth_action_policy
from .wifi_tools import WIFI_ACTIONS, wifi_action_policy


def _device_capabilities(
    system: str,
    actions: tuple[Any, ...],
    policy_for: Any,
    implementation_status: dict[str, str],
) -> list[dict[str, Any]]:
    capabilities = []
    for action in actions:
        decision = policy_for(action.id)
        capabilities.append(
            {
                "id": f"{system}.{action.id}",
                "label": action.label,
                "authorization_status": decision["status"],
                "permission_reason": decision["reason"],
                "implementation_status": implementation_status[action.id],
                "actions_executed_by_catalog": False,
            }
        )
    return capabilities


def system_capability_overview() -> dict[str, Any]:
    """Describe controls without enabling them or touching devices/networks."""
    capabilities = [
        {
            "id": "assistant.suggest",
            "label": "Offer advisory options",
            "authorization_status": "AVAILABLE_ADVISORY_ONLY",
            "permission_reason": (
                "Suggestions have no tools and are not approval or execution."
            ),
            "implementation_status": "MODEL_RESPONSE_ONLY",
            "actions_executed_by_catalog": False,
        },
        {
            "id": "engine.stop_inference",
            "label": "Stop engine inference",
            "authorization_status": "AVAILABLE_VIA_ENGINE_RUNTIME_STOP",
            "permission_reason": (
                "A caller may invoke EngineRuntime.stop(); it closes inference "
                "admission and asks providers to cancel pending work."
            ),
            "implementation_status": "RUNTIME_HOOK_NO_GLOBAL_UI_BUTTON",
            "effect_limit": (
                "Does not roll back completed work or stop unrelated external processes."
            ),
            "actions_executed_by_catalog": False,
        },
        {
            "id": "system.reset",
            "label": "Reset all systems",
            "authorization_status": "NOT_AVAILABLE_NO_GLOBAL_RESET",
            "permission_reason": (
                "No global reset target or verified rollback contract exists; "
                "use a subsystem-specific, reviewed reset only if provided."
            ),
            "implementation_status": "NOT_IMPLEMENTED",
            "actions_executed_by_catalog": False,
        },
        {
            "id": "system.mode_change",
            "label": "Change all system modes",
            "authorization_status": "NOT_AVAILABLE_NO_GLOBAL_MODE",
            "permission_reason": (
                "Modes are subsystem-specific and must use that subsystem's "
                "own capability and permission checks."
            ),
            "implementation_status": "NOT_IMPLEMENTED",
            "actions_executed_by_catalog": False,
        },
        {
            "id": "jukebox.play",
            "label": "Open a selected jukebox track",
            "authorization_status": "USER_INITIATED_ONLY",
            "permission_reason": (
                "The console selection opens a registered URL in the system "
                "browser; it does not verify playback or provide a global stop."
            ),
            "implementation_status": "MANUAL_BROWSER_URL_OPEN",
            "actions_executed_by_catalog": False,
        },
    ]
    capabilities.extend(
        _device_capabilities(
            "bluetooth",
            BLUETOOTH_ACTIONS,
            bluetooth_action_policy,
            {
                "inventory": "READ_ONLY_STATUS_FUNCTION",
                "discover": "POLICY_ONLY_NO_SCAN_EXECUTOR",
                "pair": "POLICY_ONLY_NO_PAIR_EXECUTOR",
                "connect": "POLICY_ONLY_NO_CONNECT_EXECUTOR",
            },
        )
    )
    capabilities.extend(
        _device_capabilities(
            "wifi",
            WIFI_ACTIONS,
            wifi_action_policy,
            {
                "inventory": "READ_ONLY_STATUS_FUNCTION",
                "scan": "POLICY_ONLY_NO_SCAN_EXECUTOR",
                "connect": "POLICY_ONLY_NO_CONNECT_EXECUTOR",
                "hotspot": "POLICY_ONLY_NO_HOTSPOT_EXECUTOR",
                "credentials": "BLOCKED_NO_CREDENTIAL_INTERFACE",
            },
        )
    )
    return {
        "protocol": "AETHER_SYSTEM_CAPABILITIES_V1",
        "mode": "READ_ONLY_OVERVIEW",
        "capabilities": capabilities,
        "stop_control": {
            "available": True,
            "scope": "EngineRuntime inference lifecycle only",
            "global_ui_button_wired": False,
            "rollback_guaranteed": False,
        },
        "reset_control": {
            "available": False,
            "reason": "No verified system-wide reset is implemented.",
        },
        "actions_executed": False,
    }