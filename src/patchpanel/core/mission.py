from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from ipaddress import IPv4Address
from pathlib import Path
from typing import Annotated, Literal

import msgspec

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Badge
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.topology import World
from patchpanel.network.acl import AclAction
from patchpanel.network.firewall import Firewall
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.frame import L3Payload, TcpSegment


@dataclass
class MissionState:
    world: World
    switches: Mapping[str, Switch] = field(default_factory=dict)
    firewalls: Mapping[str, Firewall] = field(default_factory=dict)
    domains: Mapping[str, Domain] = field(default_factory=dict)
    hosts: Mapping[str, ShellState] = field(default_factory=dict)

    detection_level: int = 0
    camera_sightings: set[tuple[str, str]] = field(default_factory=set)
    closed_incidents: set[str] = field(default_factory=set)
    containment_ms: dict[str, int] = field(default_factory=dict)
    assignments: set[str] = field(default_factory=set)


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


class SpanMirror(SwitchPortObjective, tag="span_mirror"):
    destination: str

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        return switch is not None and any(
            session.destination == self.destination and session.sources.get(self.port) == "both"
            for session in switch.span.sessions.values()
        )


class ArpInspection(SwitchPortObjective, tag="arp_inspection"):
    vlan: VlanId

    def matches(self, state: MissionState) -> bool:
        switch = self.target(state)
        return (switch is not None and switch.access_vlan(self.port) == self.vlan
                and self.vlan in switch.dai.vlans and self.port not in switch.dai.trusted_ports)


class JournalRecord(Objective, tag="journal_record"):
    host: str
    unit: str

    def matches(self, state: MissionState) -> bool:
        host = state.hosts.get(self.host)
        return host is not None and any(entry.unit == self.unit for entry in host.journal)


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


class StealthCap(Objective, tag="stealth_cap"):
    max_detection: Annotated[int, msgspec.Meta(ge=0, le=100)]

    def matches(self, state: MissionState) -> bool:
        return state.detection_level <= self.max_detection


class NoCameraSightings(Objective, tag="no_camera_sightings"):
    actor: str = "player"
    camera: str | None = None

    def matches(self, state: MissionState) -> bool:
        return not any(actor == self.actor and (self.camera is None or camera == self.camera)
                       for actor, camera in state.camera_sightings)


class IncidentClosed(Objective, tag="incident_closed"):
    entity: str

    def matches(self, state: MissionState) -> bool:
        return self.entity in state.closed_incidents


class CredentialObtained(Objective, tag="credential_obtained"):
    credential: str
    actor: str = "player"

    def matches(self, state: MissionState) -> bool:
        return any((isinstance(item, Badge) and item.id == self.credential)
                   or (isinstance(item, RFIDCloner) and item.credential_id == self.credential)
                   for actor in state.world.actors if actor.id == self.actor for item in actor.inventory)


class DomainAdminReached(Objective, tag="domain_admin_reached"):
    domain: str
    host: str

    def matches(self, state: MissionState) -> bool:
        host = state.hosts.get(self.host)
        if host is None or host.directory is None or not host.has_directory_session:
            return False
        domain = host.directory.domain
        return domain.name.casefold() == self.domain.casefold() and "domain admins" in domain.groups_for(host.user)


class ContainmentTime(Objective, tag="containment_time"):
    host: str
    max_ms: Annotated[int, msgspec.Meta(ge=0)]

    def matches(self, state: MissionState) -> bool:
        elapsed = state.containment_ms.get(self.host)
        return elapsed is not None and elapsed <= self.max_ms


class ReachLocation(Objective, tag="reach_location"):
    room: str
    tile: tuple[int, int] | None = None
    actor: str = "player"

    optional: bool = False
    def matches(self, state: MissionState) -> bool:
        return any(a.id == self.actor and not a.in_transit and a.room_id == self.room
                   and (self.tile is None or a.position == self.tile) for a in state.world.actors)


class Assignment(Objective, tag="assignment"):
    """An authored work order or a physical checkpoint in the tower."""
    host: str
    action: Literal["patch", "restore", "dismiss", "access", "collect", "relay", "extract"]
    evidence: str = ""

    def matches(self, state: MissionState) -> bool:
        return self.id in state.assignments


type MissionObjective = Assignment | SpanMirror | ArpInspection | JournalRecord | ReachLocation | LinkState | AccessVlan | TrunkVlan | Dot1xStatus | PacketBlock | DirectoryEvent | PortSecurityState | TcpAcl | ServiceState | MabEnabled | AccountLocked | StealthCap | NoCameraSightings | IncidentClosed | CredentialObtained | DomainAdminReached | ContainmentTime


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
