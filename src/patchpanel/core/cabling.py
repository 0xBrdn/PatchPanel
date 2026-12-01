from collections.abc import Iterable
from dataclasses import dataclass

from patchpanel.core.world import PatchPanel


@dataclass(frozen=True)
class PortRef:
    owner_id: str
    port_id: str | None = None


@dataclass(frozen=True)
class EthernetCable:
    id: str


class Cabling:
    def __init__(self) -> None:
        self._connections: dict[PortRef, EthernetCable] = {}

    def ports_for(self, cable: EthernetCable) -> tuple[PortRef, ...]:
        return tuple(port for port, attached in self._connections.items() if attached == cable)

    def plug(self, cable: EthernetCable, port: PortRef) -> None:
        if port in self._connections:
            raise ValueError(f"Port is occupied: {port}")
        if len(self.ports_for(cable)) == 2:
            raise ValueError(f"Both ends of cable {cable.id} are plugged in")
        self._connections[port] = cable

    def unplug(self, cable: EthernetCable, port: PortRef) -> None:
        if self._connections.get(port) != cable:
            raise ValueError(f"Cable {cable.id} is not plugged into {port}")
        del self._connections[port]

    def trace_path(self, interface: PortRef, panels: Iterable[PatchPanel]) -> tuple[PortRef, ...]:
        """Follow wiring from a device interface to the last reachable port."""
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
