from collections.abc import Callable, Iterable
from enum import IntEnum

from patchpanel.core.events import EventBus, LinkStateChanged, PortRef
from patchpanel.core.world import PhysicalDevice
from patchpanel.siem.correlation import Severity
from patchpanel.siem.triage import IncidentSeverityChanged


class LedState(IntEnum):
    OFF = 0
    LINK = 1
    ACTIVITY = 2


class DeviceLeds:
    def __init__(self, devices: Iterable[PhysicalDevice], events: EventBus) -> None:
        self.device_ports: dict[str, list[PortRef]] = {}
        self.rack_ports: dict[str, list[PortRef]] = {}
        self._links: dict[PortRef, bool] = {}
        for device in devices:
            ports = self.device_ports.setdefault(device.id, [])
            for interface in device.interfaces:
                port = PortRef(device.id, interface.id)
                ports.append(port)
                self._links[port] = interface.link_up and interface.admin_up
            if device.rack_id is not None:
                self.rack_ports.setdefault(device.rack_id, []).extend(ports)
        self._counts: dict[PortRef, int] = {}
        self._active_until: dict[PortRef, float] = {}
        self._alerts: set[tuple[str, float]] = set()
        self._next_sample = 0.0
        events.subscribe(LinkStateChanged, self._link_changed)
        events.subscribe(IncidentSeverityChanged, self._severity_changed)

    def _link_changed(self, event: LinkStateChanged) -> None:
        if event.port in self._links:
            self._links[event.port] = event.link_up
            self._active_until.pop(event.port, None)
            self._counts.pop(event.port, None)

    def _severity_changed(self, event: IncidentSeverityChanged) -> None:
        key = event.entity, event.started_at
        if event.severity == Severity.HIGH:
            self._alerts.add(key)
        else:
            self._alerts.discard(key)

    def sample(self, now: float, packet_count: Callable[[PortRef], int]) -> None:
        if now < self._next_sample:
            return
        self._next_sample = now + 0.2
        for port, up in self._links.items():
            if up:
                count = packet_count(port)
                if count > self._counts.get(port, count):
                    self._active_until[port] = now + 0.1
                self._counts[port] = count

    def state(self, port: PortRef, now: float, *, show_activity: bool = True) -> LedState:
        if not self._links[port]:
            return LedState.OFF
        if show_activity and now < self._active_until.get(port, 0.0):
            return LedState.ACTIVITY
        return LedState.LINK

    def alert_lit(self, now: float) -> bool:
        return bool(self._alerts) and int(now * 2) % 2 == 0
