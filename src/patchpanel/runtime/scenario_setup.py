from ipaddress import IPv4Interface
from typing import Literal

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.state import Service
from patchpanel.core.mission import MissionState
from patchpanel.core.mission_monitor import MissionMonitor
from patchpanel.core.scenario import ScenarioSpec
from patchpanel.runtime.scenario_incident import load_directory_replay, load_incident
from patchpanel.runtime.scenario_nac import configure_nac
from patchpanel.runtime.scenario_state import ScenarioState, host_state


def configure_mission(layout: ScenarioState, settings: ScenarioSpec, role: Literal["Blue", "Red"]) -> MissionMonitor:
    """Bind scenario configuration and objectives to the very devices the player operates."""
    if settings.operation and role == "Blue":
        for device in layout.world.devices:
            if device.kind == "workstation":
                host_state(layout, device.id).services["tower.service"] = Service("Tower operations", active=True)
    if settings.nac:
        configure_nac(layout, settings.nac)
    configs = settings.initial_ios
    for name, commands in configs.items():
        session = IosSession(name, IosMode.CONFIG, layout.ios_devices[name], layout.world.cabling)
        for command in commands:
            session.execute(command)
    addresses = settings.host_addresses
    for name, interfaces in addresses.items():
        state = host_state(layout, name)
        for port, cidr in interfaces.items():
            address = IPv4Interface(cidr)
            nic, _ = state.interfaces[port]
            nic.address = address.ip
            state.interfaces[port] = nic, address.network.prefixlen
    if settings.incident:
        load_incident(layout, settings.incident)
    if settings.directory_replay:
        load_directory_replay(layout, settings.directory_replay)
    journals = settings.journal
    for name, entries in journals.items():
        if not any(device.id == name for device in layout.world.devices):
            raise ValueError(f"Unknown journal host: {name}")
        host_state(layout, name).journal.extend(entries)
    services = settings.services
    for name, units in services.items():
        if not any(device.id == name for device in layout.world.devices):
            raise ValueError(f"Unknown service host: {name}")
        host_state(layout, name).services.update(units)
    state = MissionState(layout.world, layout.ios_devices, layout.firewalls, {d.name: d for d in layout.domains}, layout.linux_hosts)
    return MissionMonitor(settings.objectives, state, role=role, duration_ms=settings.duration_ms,
                             detection_limit=settings.detection_limit, operation=settings.operation)
