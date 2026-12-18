from aether_engine.bluetooth_tools import (
    BLUETOOTH_ACTIONS,
    bluetooth_action_policy,
)


def test_bluetooth_actions_are_explicit_and_bounded():
    assert {action.id for action in BLUETOOTH_ACTIONS} == {"inventory", "discover", "pair", "connect"}


def test_bluetooth_inventory_is_allowed_but_mutations_are_blocked():
    inventory = bluetooth_action_policy("inventory")
    pair = bluetooth_action_policy("pair")
    connect = bluetooth_action_policy("connect")

    assert inventory["allowed"] is True
    assert pair["status"] == "REQUIRES_HUMAN_APPROVAL"
    assert connect["status"] == "REQUIRES_HUMAN_APPROVAL"
