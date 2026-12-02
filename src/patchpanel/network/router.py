from collections.abc import Mapping
from ipaddress import IPv4Interface, IPv4Network
from types import MappingProxyType

from patchpanel.core.world import PhysicalDevice


class Router:
    def __init__(self, device: PhysicalDevice) -> None:
        self.device = device
        self._addresses: dict[str, IPv4Interface] = {}

    @property
    def addresses(self) -> Mapping[str, IPv4Interface]:
        return MappingProxyType(self._addresses)

    @property
    def connected_routes(self) -> dict[IPv4Network, str]:
        return {
            self._addresses[port.id].network: port.id
            for port in self.device.interfaces
            if port.admin_up and port.link_up and port.id in self._addresses
        }

    def set_address(self, port_id: str, address: IPv4Interface | str | None) -> None:
        if not any(port.id == port_id for port in self.device.interfaces):
            raise ValueError(f"Unknown router interface: {port_id}")
        if address is None:
            self._addresses.pop(port_id, None)
            return

        interface = IPv4Interface(address)
        network = interface.network
        if network.prefixlen < 31 and interface.ip in (network.network_address, network.broadcast_address):
            raise ValueError(f"Unusable host address: {interface}")
        for other_port, other in self._addresses.items():
            if other_port != port_id and network.overlaps(other.network):
                raise ValueError(f"{network} overlaps {other.network} on {other_port}")
        self._addresses[port_id] = interface
