import pytest

from patchpanel.cli.ios.mode import IosMode

pytestmark = pytest.mark.v1


def test_ios_modes_have_distinct_identifiers() -> None:
    assert {mode.name: mode.value for mode in IosMode} == {
        "USER": "user",
        "PRIV": "priv",
        "CONFIG": "config",
        "CONFIG_IF": "config-if",
        "CONFIG_VLAN": "config-vlan",
        "CONFIG_ISAKMP": "config-isakmp",
        "CONFIG_CRYPTO_MAP": "config-crypto-map",
        "CONFIG_LINE": "config-line",
        "CONFIG_VRF": "config-vrf",
        "CONFIG_ROUTER": "config-router",
    }
