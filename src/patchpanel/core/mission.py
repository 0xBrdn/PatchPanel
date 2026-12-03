from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from ipaddress import IPv4Address
from pathlib import Path
from typing import Annotated, Literal

import msgspec

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.acl import AclAction
from patchpanel.packets.frame import L3Payload, TcpSegment
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.topology import World
from patchpanel.network.firewall import Firewall
from patchpanel.network.switch import Dot1xState, Switch


@dataclass
class MissionState:
    world: World
    switches: Mapping[str, Switch] = field(default_factory=dict)
    firewalls: Mapping[str, Firewall] = field(default_factory=dict)
    domains: Mapping[str, Domain] = field(default_factory=dict)
    hosts: Mapping[str, ShellState] = field(default_factory=dict)


type VlanId = Annotated[int, msgspec.Meta(ge=1, le=4094)]


class Objective(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: Annotated[str, msgspec.Meta(min_length=1)]


class LinkState(Objective, tag="link_state"):
    device: str
    port: str
    up: bool

    def matches(self, state: MissionState) -> bool:
        return any(port.link_up == self.up for device in state.world.devices if device.id == self.device
                   for port in device.interfaces if port.id == self.port)


class SwitchPortObjective(Objective):
    switch: str
    port: str

    def target(self, state: MissionState) -> Switch | None:
        switch = state.switches.get(self.switch)
        if switch and any(port.id == self.port for port in switch.device.interfaces):
            return switch
        return None


class AccessVlan(SwitchPortObjective, tag="access_vlan"):
    vlan: VlanId

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        if switch is None:
            return False
        config = switch.port_vlans(self.port)
        return not config.trunk and config.access_vlan == self.vlan


class TrunkVlan(SwitchPortObjective, tag="trunk_vlan"):
    native: VlanId
    allowed: frozenset[VlanId] | None

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        if switch is None:
            return False
        config = switch.port_vlans(self.port)
        return config.trunk and config.native_vlan == self.native and config.trunk_allowed == self.allowed


class PortSecurityState(SwitchPortObjective, tag="port_security"):
    enabled: bool

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        return switch is not None and switch.port_security(self.port).enabled == self.enabled


class TcpAcl(SwitchPortObjective, tag="tcp_acl"):
    direction: Literal["in", "out"]
    source: str
    destination: str
    destination_port: Annotated[int, msgspec.Meta(ge=0, le=65535)]
    action: AclAction

    def __post_init__(self):
        IPv4Address(self.source)
        IPv4Address(self.destination)

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        if switch is None:
            return False
        router = switch.routing
        number = router.access_groups.get((self.port, self.direction))
        acl = router.access_lists.get(number)
        if acl is None:
            return False
        packet = L3Payload(IPv4Address(self.source), IPv4Address(self.destination), 6,
                           TcpSegment(49152, self.destination_port))
        return acl.evaluate(packet) == self.action


class ServiceState(Objective, tag="service_state"):
    host: str
    unit: str
    active: bool

    def matches(self, state: MissionState) -> bool:
        host = state.hosts.get(self.host)
        service = host.services.get(self.unit) if host else None
        return service is not None and service.active == self.active


class MabEnabled(SwitchPortObjective, tag="mab_enabled"):
    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        return switch is not None and switch.mab_enabled(self.port)


class Dot1xStatus(SwitchPortObjective, tag="dot1x_status"):
    status: Dot1xState | None

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        return switch is not None and switch.dot1x_state(self.port) == self.status


class PacketBlock(Objective, tag="packet_block"):
    firewall: str
    source_ip: str | None = None
    destination_ip: str | None = None
    protocol: Annotated[int, msgspec.Meta(ge=0, le=255)] | None = None
    destination_port: Annotated[int, msgspec.Meta(ge=0, le=65535)] | None = None

    def __post_init__(self):
        for address in (self.source_ip, self.destination_ip):
            if address is not None:
                IPv4Address(address)

    def matches(self, state: MissionState) -> bool:
        firewall = state.firewalls.get(self.firewall)
        return firewall is not None and any(
            (self.source_ip is None or str(alert.source_ip) == self.source_ip)
            and (self.destination_ip is None or str(alert.destination_ip) == self.destination_ip)
            and (self.protocol is None or alert.protocol == self.protocol)
            and (self.destination_port is None or alert.destination_port == self.destination_port)
            for alert in firewall.alerts
        )


class AccountLocked(Objective, tag="account_locked"):
    domain: str
    account: str

    def matches(self, state: MissionState) -> bool:
        domain = state.domains.get(self.domain)
        user = domain.users.get(self.account.casefold()) if domain else None
        return user is not None and user.locked


class DirectoryEvent(Objective, tag="ad_event"):
    domain: str
    event_id: EventId
    account: str | None = None
    group: str | None = None

    def matches(self, state: MissionState) -> bool:
        domain = state.domains.get(self.domain)
        return domain is not None and any(
            event.event_id == self.event_id
            and (self.account is None or event.account.casefold() == self.account.casefold())
            and (self.group is None or (event.group is not None and event.group.casefold() == self.group.casefold()))
            for event in domain.security_events
        )


type MissionObjective = LinkState | AccessVlan | TrunkVlan | Dot1xStatus | PacketBlock | DirectoryEvent | PortSecurityState | TcpAcl | ServiceState | MabEnabled | AccountLocked


def load_objectives(path: Path) -> tuple[MissionObjective, ...]:
    data = load_yaml(path)
    try:
        objectives = msgspec.convert(data["objectives"], tuple[MissionObjective, ...])
        if len({objective.id for objective in objectives}) != len(objectives):
            raise ValueError("Duplicate objective ID")
        return objectives
    except (KeyError, ValueError) as error:
        raise SchemaError(f"{path}: {error}") from error


def evaluate_objectives(objectives: Sequence[MissionObjective], state: MissionState) -> dict[str, bool]:
    return {objective.id: objective.matches(state) for objective in objectives}
