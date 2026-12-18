from aether_engine.system_capabilities import system_capability_overview


def test_overview_explains_stop_reset_and_play_limits():
    overview = system_capability_overview()
    capabilities = {item["id"]: item for item in overview["capabilities"]}

    assert overview["mode"] == "READ_ONLY_OVERVIEW"
    assert overview["actions_executed"] is False
    assert overview["stop_control"]["available"] is True
    assert overview["stop_control"]["global_ui_button_wired"] is False
    assert overview["stop_control"]["rollback_guaranteed"] is False
    assert capabilities["engine.stop_inference"]["effect_limit"]
    assert overview["reset_control"]["available"] is False
    assert capabilities["system.reset"]["implementation_status"] == "NOT_IMPLEMENTED"
    assert capabilities["jukebox.play"]["implementation_status"] == (
        "MANUAL_BROWSER_URL_OPEN"
    )


def test_radio_actions_distinguish_permission_from_implementation():
    overview = system_capability_overview()
    capabilities = {item["id"]: item for item in overview["capabilities"]}

    assert capabilities["bluetooth.inventory"]["authorization_status"] == "ALLOWED"
    assert capabilities["bluetooth.discover"]["authorization_status"] == (
        "REQUIRES_USER_SCOPE"
    )
    assert capabilities["bluetooth.discover"]["implementation_status"] == (
        "POLICY_ONLY_NO_SCAN_EXECUTOR"
    )
    assert capabilities["wifi.connect"]["authorization_status"] == (
        "REQUIRES_HUMAN_APPROVAL"
    )
    assert capabilities["wifi.connect"]["implementation_status"] == (
        "POLICY_ONLY_NO_CONNECT_EXECUTOR"
    )
    assert capabilities["wifi.credentials"]["authorization_status"] == "BLOCKED"
    assert capabilities["wifi.credentials"]["implementation_status"] == (
        "BLOCKED_NO_CREDENTIAL_INTERFACE"
    )