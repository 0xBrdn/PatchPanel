"""Scenario services shared by both presentation clients."""
from dataclasses import dataclass, field

from patchpanel.ad.domain import Domain
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.topology import World
from patchpanel.network.firewall import Firewall
from patchpanel.network.host import HostNic
from patchpanel.network.switch import Switch


@dataclass
class ScenarioState:
    world: World
    ios_devices: dict[str, Switch] = field(default_factory=dict)
    linux_hosts: dict[str, ShellState] = field(default_factory=dict)
    domains: list[Domain] = field(default_factory=list)
    firewalls: dict[str, Firewall] = field(default_factory=dict)


def host_state(layout: ScenarioState, target_id: str) -> ShellState:
    if target_id not in layout.linux_hosts:
        device = next(device for device in layout.world.devices if device.id == target_id)
        state = ShellState("operator", device.id, clock=layout.world.clock, events=layout.world.cabling.events)
        for interface in device.interfaces:
            if interface.mac_address is not None:
                state.attach_interface(HostNic(interface), 32)
        layout.linux_hosts[target_id] = state
    return layout.linux_hosts[target_id]
