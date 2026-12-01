from dataclasses import dataclass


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
