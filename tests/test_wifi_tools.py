from aether_engine import device_tools
from aether_engine.wifi_tools import (
    WIFI_ACTIONS,
    wifi_action_policy,
)


def test_wifi_actions_are_explicit_and_secret_safe():
    assert {action.id for action in WIFI_ACTIONS} == {"inventory", "scan", "connect", "hotspot", "credentials"}


def test_wifi_mutations_and_credentials_are_blocked_without_approval():
    inventory = wifi_action_policy("inventory")
    scan = wifi_action_policy("scan")
    connect = wifi_action_policy("connect")
    credentials = wifi_action_policy("credentials")

    assert inventory["allowed"] is True
    assert scan["status"] == "REQUIRES_USER_SCOPE"
    assert connect["status"] == "REQUIRES_HUMAN_APPROVAL"
    assert credentials["status"] == "BLOCKED"


def test_device_inventory_excludes_identifiers_and_never_acts(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(device_tools.platform, "system", lambda: "Windows")
    monkeypatch.setattr(device_tools.shutil, "which", lambda _name: "powershell.exe")
    monkeypatch.setattr(device_tools, "_hotspot_state", lambda _executable: "off")
    monkeypatch.setattr(device_tools.subprocess, "run", lambda *_args, **_kwargs: SimpleNamespace(
        returncode=0,
        stdout='[{"Class":"Net","FriendlyName":"Adapter","Status":"OK","InstanceId":"secret-id"}]',
    ))
    result = device_tools.device_inventory()
    assert result["devices"] == [{"category": "Net", "name": "Adapter", "status": "OK"}]
    assert result["airdrop"] == "unsupported_on_windows"
    assert result["hotspot"] == "off"
    assert result["actionsExecuted"] is False


def test_device_inventory_fails_closed_on_non_windows(monkeypatch):
    monkeypatch.setattr(device_tools.platform, "system", lambda: "Linux")
    result = device_tools.device_inventory()
    assert result["inventoryStatus"] == "unsupported_platform"
    assert result["devices"] == []


def test_hotspot_query_is_read_only(monkeypatch):
    from types import SimpleNamespace

    calls = []
    def fake_run(command, **_kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stdout="Off\n")

    monkeypatch.setattr(device_tools.subprocess, "run", fake_run)
    assert device_tools._hotspot_state("powershell.exe") == "off"
    assert "TetheringOperationalState" in calls[0][-1]
    assert "StartTethering" not in calls[0][-1]
