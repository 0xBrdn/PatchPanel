from collections.abc import Iterable
from dataclasses import dataclass

from patchpanel.core.clock import SimClock
from patchpanel.core.gadgets.lan_tap import LanTap
from patchpanel.packets.frame import EthernetFrame
from patchpanel.core.events import CablePlugged, CableUnplugged, EventBus, LinkStateChanged
from patchpanel.core.events import PortRef as PortRef
from patchpanel.core.world import PatchPanel, PhysicalDevice, WallJack


@dataclass(frozen=True)
class EthernetCable:
    id: str


@dataclass(frozen=True)
class Riser:
    """A fixed cable run between wall jacks on different floors."""

    id: str
    jack_a_id: str
    jack_b_id: str


class Cabling:
    def __init__(
        self,
        *,
        devices: Iterable[PhysicalDevice] = (),
        wall_jacks: Iterable[WallJack] = (),
        panels: Iterable[PatchPanel] = (),
        risers: Iterable[Riser] = (),
        events: EventBus | None = None,
    ) -> None:
        self.events = events if events is not None else EventBus()
        self._taps: dict[EthernetCable, LanTap] = {}
        self._splicing: set[EthernetCable] = set()
        self._connections: dict[PortRef, EthernetCable] = {}
        self._interfaces = {
            PortRef(device.id, interface.id): interface
            for device in devices
            for interface in device.interfaces
        }
        self._wall_jacks = {jack.id: jack for jack in wall_jacks}
        self._risers = tuple(risers)
        if len({riser.id for riser in self._risers}) != len(self._risers):
            raise ValueError("Duplicate riser ID")
        for riser in self._risers:
            if riser.jack_a_id == riser.jack_b_id:
                raise ValueError(f"Riser {riser.id} requires two different wall jacks")
            if {riser.jack_a_id, riser.jack_b_id} - self._wall_jacks.keys():
                raise ValueError(f"Unknown wall jack on riser {riser.id}")
        self._rear_links = self._rear_wiring(panels)
        self._refresh_links()

    def cable_at(self, port: PortRef) -> EthernetCable | None:
        return self._connections.get(port)

    def ports_for(self, cable: EthernetCable) -> tuple[PortRef, ...]:
        return tuple(port for port, attached in self._connections.items() if attached == cable)

    def connected_cables(self) -> tuple[EthernetCable, ...]:
        return tuple(dict.fromkeys(self._connections.values()))

    def plug(self, cable: EthernetCable, port: PortRef) -> None:
        if port in self._connections:
            raise ValueError(f"Port is occupied: {port}")
        if len(self.ports_for(cable)) == 2:
            raise ValueError(f"Both ends of cable {cable.id} are plugged in")
        self._connections[port] = cable
        self._refresh_links(CablePlugged(cable.id, port))

    def unplug(self, cable: EthernetCable, port: PortRef) -> None:
        if self._connections.get(port) != cable:
            raise ValueError(f"Cable {cable.id} is not plugged into {port}")
        del self._connections[port]
        self._refresh_links(CableUnplugged(cable.id, port))

    def splice_tap(self, cable: EthernetCable, tap: LanTap, clock: SimClock) -> None:
        if len(self.ports_for(cable)) != 2:
            raise ValueError("A tap requires a cable connected at both ends")
        if cable in self._taps or any(installed.id == tap.id for installed in self._taps.values()):
            raise ValueError("Cable or tap already in use")
        if tap.monitor_port not in self._interfaces:
            raise ValueError("Unknown tap monitor interface")
        self._taps[cable] = tap
        self._splicing.add(cable)

        def restore() -> None:
            self._splicing.remove(cable)
            self._refresh_links()

        clock.schedule(1, restore)
        self._refresh_links()

    def transmit(self, source: PortRef, frame: EthernetFrame) -> PortRef | None:
        """Pass a simulated frame to the far interface and mirror headers on tapped segments."""
        interface = self._interfaces.get(source)
        if interface is None or not interface.link_up:
            return None
        path = self.trace_path(source)
        if len(path) < 2 or path[-1] not in self._interfaces:
            return None
        for port in path[::2]:
            cable = self._connections[port]
            if cable in self._taps:
                self._taps[cable].mirror(frame)
        return path[-1]

    def set_wall_jack_admin_up(self, jack_id: str, admin_up: bool) -> None:
        self._wall_jacks[jack_id].admin_up = admin_up
        self._refresh_links()

    def set_interface_admin_up(self, port: PortRef, admin_up: bool) -> None:
        self._interfaces[port].admin_up = admin_up
        self._refresh_links()

    def _refresh_links(self, cause: CablePlugged | CableUnplugged | None = None) -> None:
        changes: list[LinkStateChanged] = []
        disabled = {PortRef(jack.id) for jack in self._wall_jacks.values() if not jack.admin_up}
        for port, interface in self._interfaces.items():
            path = self.trace_path(port)
            peer = self._interfaces.get(path[-1])
            link_up = (
                len(path) > 1
                and interface.admin_up
                and peer is not None
                and peer.admin_up
                and disabled.isdisjoint(path)
            )
            if interface.link_up != link_up:
                interface.link_up = link_up
                changes.append(LinkStateChanged(port, link_up))
        if cause is not None:
            self.events.publish(cause)
        for change in changes:
            self.events.publish(change)

    def _rear_wiring(self, panels: Iterable[PatchPanel]) -> dict[PortRef, PortRef]:
        rear_links: dict[PortRef, PortRef] = {}

        def connect(left: PortRef, right: PortRef) -> None:
            if left in rear_links or right in rear_links:
                raise ValueError(f"Ambiguous rear wiring between {left} and {right}")
            rear_links[left] = right
            rear_links[right] = left

        for riser in self._risers:
            connect(PortRef(riser.jack_a_id), PortRef(riser.jack_b_id))
        for panel in panels:
            for front_id, jack_id in panel.wall_jack_by_front_port.items():
                if jack_id is not None:
                    connect(PortRef(jack_id), PortRef(panel.id, front_id))
        return rear_links

    def trace_path(
        self, interface: PortRef, panels: Iterable[PatchPanel] | None = None
    ) -> tuple[PortRef, ...]:
        """Follow wiring from a device interface to the last reachable port."""
        rear_links = self._rear_links if panels is None else self._rear_wiring(panels)
        path = [interface]
        while (cable := self._connections.get(path[-1])) is not None:
            if cable in self._splicing:
                break
            peer = next((port for port in self.ports_for(cable) if port != path[-1]), None)
            if peer is None or peer in path:
                break
            path.append(peer)
            rear = rear_links.get(peer)
            if rear is None or rear in path:
                break
            path.append(rear)
        return tuple(path)
