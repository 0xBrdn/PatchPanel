from enum import StrEnum


class IosMode(StrEnum):
    USER = "user"
    PRIV = "priv"
    CONFIG = "config"
    CONFIG_IF = "config-if"
    CONFIG_VLAN = "config-vlan"
    CONFIG_ROUTER = "config-router"
    CONFIG_VRF = "config-vrf"
    CONFIG_LINE = "config-line"
