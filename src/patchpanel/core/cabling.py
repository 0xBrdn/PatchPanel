from collections.abc import Iterable
from dataclasses import dataclass

from patchpanel.core.world import PatchPanel, PhysicalDevice, WallJack


@dataclass(frozen=True)
class PortRef:
    owner_id: str
    port_id: str | None = None


@dataclass(frozen=True)
class EthernetCable:
    id: str


class Cabling:
    def __init__(
        self,
        *,
        devices: Iterable[PhysicalDevice] = (),
        wall_jacks: Iterable[WallJack] = (),
        panels: Iterable[PatchPanel] = (),
    ) -> None:
        self._connections: dict[PortRef, EthernetCable] = {}
        self._interfaces = {
            PortRef(device.id, interface.id): interface
            for device in devices
            for interface in device.interfaces
        }
        self._wall_jacks = {jack.id: jack for jack in wall_jacks}
        self._rear_links = self._rear_wiring(panels)
        self._refresh_links()

    def ports_for(self, cable: EthernetCable) -> tuple[PortRef, ...]:
        return tuple(port for port, attached in self._connections.items() if attached == cable)

    def plug(self, cable: EthernetCable, port: PortRef) -> None:
        if port in self._connections:
            raise ValueError(f"Port is occupied: {port}")
        if len(self.ports_for(cable)) == 2:
            raise ValueError(f"Both ends of cable {cable.id} are plugged in")
        self._connections[port] = cable
        self._refresh_links()

    def unplug(self, cable: EthernetCable, port: PortRef) -> None:
        if self._connections.get(port) != cable:
            raise ValueError(f"Cable {cable.id} is not plugged into {port}")
        del self._connections[port]
        self._refresh_links()

    def set_wall_jack_admin_up(self, jack_id: str, admin_up: bool) -> None:
        self._wall_jacks[jack_id].admin_up = admin_up
        self._refresh_links()

    def _refresh_links(self) -> None:
        disabled = {PortRef(jack.id) for jack in self._wall_jacks.values() if not jack.admin_up}
        for port, interface in self._interfaces.items():
            path = self.trace_path(port)
            peer = self._interfaces.get(path[-1])
            interface.link_up = (
                len(path) > 1
                and interface.admin_up
                and peer is not None
                and peer.admin_up
                and disabled.isdisjoint(path)
            )

    @staticmethod
    def _rear_wiring(panels: Iterable[PatchPanel]) -> dict[PortRef, PortRef]:
        rear_links: dict[PortRef, PortRef] = {}
        for panel in panels:
            for front_id, jack_id in panel.wall_jack_by_front_port.items():
                if jack_id is None:
                    continue
                jack = PortRef(jack_id)
                front = PortRef(panel.id, front_id)
                if jack in rear_links or front in rear_links:
                    raise ValueError(f"Ambiguous rear wiring between {jack} and {front}")
                rear_links[jack] = front
                rear_links[front] = jack
        return rear_links

    def trace_path(
        self, interface: PortRef, panels: Iterable[PatchPanel] | None = None
    ) -> tuple[PortRef, ...]:
        """Follow wiring from a device interface to the last reachable port."""
        rear_links = self._rear_links if panels is None else self._rear_wiring(panels)
        path = [interface]
        while (cable := self._connections.get(path[-1])) is not None:
            peer = next((port for port in self.ports_for(cable) if port != path[-1]), None)
            if peer is None or peer in path:
                break
            path.append(peer)
            rear = rear_links.get(peer)
            if rear is None or rear in path:
                break
            path.append(rear)
        return tuple(path)
