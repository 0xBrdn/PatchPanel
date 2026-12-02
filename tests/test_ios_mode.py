from patchpanel.cli.ios.mode import IosMode


def test_ios_modes_have_distinct_identifiers() -> None:
    assert {mode.name: mode.value for mode in IosMode} == {
        "USER": "user",
        "PRIV": "priv",
        "CONFIG": "config",
        "CONFIG_IF": "config-if",
        "CONFIG_VLAN": "config-vlan",
        "CONFIG_VRF": "config-vrf",
        "CONFIG_ROUTER": "config-router",
    }
