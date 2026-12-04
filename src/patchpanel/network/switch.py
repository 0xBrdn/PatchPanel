from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from math import isfinite
from secrets import randbelow, token_bytes
from types import MappingProxyType

from patchpanel.addresses import normalize_mac
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.dai import DaiDrop, DynamicArpInspection
from patchpanel.network.dhcp_snooping import DhcpSnooping
from patchpanel.network.lacp import MemberState, PortChannels
from patchpanel.network.mab import MabSession
from patchpanel.network.port_security import PortSecurity, ViolationMode
from patchpanel.network.radius import RadiusServer
from patchpanel.network.router import Router
from patchpanel.network.span import LocalSpan, SpanDirection
from patchpanel.packets.eapol import (
    EAPOL_ETHERTYPE, PAE_GROUP_MAC, EapFailure, EapolStart, EapRequestIdentity,
    EapResponse, EapSuccess,
)
from patchpanel.packets.frame import EthernetFrame
from patchpanel.packets.lacp import LACP_ETHERTYPE, LACP_GROUP_MAC, LacpPdu
from patchpanel.packets.radius import AccessAccept, AccessReject, AccessRequest


@dataclass(frozen=True)
class _EapExchange:
    client: str
    identifier: int
    identity: bytes = b""
    challenge: bytes = b""


@dataclass(frozen=True)
class MacEntry:
    port_id: str
    last_seen: float


@dataclass(frozen=True)
class PortVlans:
    trunk: bool = False
    access_vlan: int = 1
    native_vlan: int = 1
    trunk_allowed: frozenset[int] | None = None

    @property
    def untagged_vlan(self) -> int:
        return self.native_vlan if self.trunk else self.access_vlan

    def carries(self, vlan_id: int) -> bool:
        if self.trunk:
            return self.trunk_allowed is None or vlan_id in self.trunk_allowed
        return vlan_id == self.access_vlan


_DEFAULT_ACCESS = PortVlans()
_DEFAULT_SECURITY = PortSecurity()


class StpState(StrEnum):
    FORWARDING = "forwarding"
    BLOCKING = "blocking"


class Dot1xState(StrEnum):
    UNAUTHORIZED = "unauthorized"
    AUTHORIZED = "authorized"


class Switch:
    def __init__(
        self, device: PhysicalDevice, aging_seconds: float = 300, *, radius: tuple[RadiusServer, bytes] | None = None
    ) -> None:
        if not isfinite(aging_seconds) or aging_seconds <= 0:
            raise ValueError("MAC aging time must be finite and positive")
        if radius is not None and not radius[1]:
            raise ValueError("RADIUS requires a shared secret")
        self.hostname: str | None = None
        self.startup_config: str | None = None
        self.device = device
        self.routing = Router(device)
        self.management = self.routing.management
        self.span = LocalSpan(device.id, device.interfaces)
        self.dhcp_snooping = DhcpSnooping()
        self.dai = DynamicArpInspection(self.dhcp_snooping)
        self.aging_seconds = aging_seconds
        self._table: dict[tuple[int, str], MacEntry] = {}
        self._vlans = {1: "default"}
        self._port_vlans: dict[str, PortVlans] = {}
        self._port_security: dict[str, PortSecurity] = {}
        self._sticky: dict[tuple[int, str], str] = {}
        self._err_disabled: set[str] = set()
        self._violations: dict[str, int] = {}
        self._blocked_ports: set[str] = set()
        self._authenticator_mac = "02:" + token_bytes(5).hex(":")
        self.port_channels = PortChannels(
            self._authenticator_mac, (port.id for port in device.interfaces), lambda name: self._can_forward(self._port(name))
        )
        self._exchanges: dict[str, _EapExchange] = {}
        self._radius = radius
        self.system_auth_control = False
        self._auto_ports: set[str] = set()
        self._mab_config: dict[str, tuple[RadiusServer, bytes, float] | None] = {}
        self._dot1x: dict[str, Dot1xState] = {}
        self._session_vlans: dict[str, int] = {}
        self._mab: dict[str, MabSession] = {}
        self.on_eapol: Callable[[str, EthernetFrame], None] | None = None

    def dot1x_state(self, port_id: str) -> Dot1xState | None:
        self._port(port_id)
        return self._dot1x.get(port_id)

    def set_dot1x_enabled(self, port_id: str, enabled: bool) -> None:
        self._port(port_id)
        if enabled and not self.system_auth_control:
            self.set_system_auth_control(True)
        if not enabled:
            self.disable_mab(port_id)
        self.set_port_control_auto(port_id, enabled)

    def set_system_auth_control(self, enabled: bool) -> None:
        self.system_auth_control = enabled
        for port_id in self._auto_ports:
            self._sync_authentication(port_id)

    def port_control_auto(self, port_id: str) -> bool:
        return port_id in self._auto_ports

    def mab_enabled(self, port_id: str) -> bool:
        return port_id in self._mab_config

    def set_port_control_auto(self, port_id: str, enabled: bool) -> None:
        self._port(port_id)
        if enabled:
            self._auto_ports.add(port_id)
        else:
            self._auto_ports.discard(port_id)
        self._sync_authentication(port_id)

    def set_mab_enabled(self, port_id: str, enabled: bool) -> None:
        self._port(port_id)
        if enabled:
            self._mab_config.setdefault(port_id, None)
            self._sync_authentication(port_id)
        else:
            self.disable_mab(port_id)

    def _sync_authentication(self, port_id: str) -> None:
        if not self.system_auth_control or port_id not in self._auto_ports:
            self._exchanges.pop(port_id, None)
            self._mab.pop(port_id, None)
            self._session_vlans.pop(port_id, None)
            if self._dot1x.pop(port_id, None) is not None:
                self._forget_port(port_id)
            return
        if port_id not in self._dot1x:
            self._dot1x[port_id] = Dot1xState.UNAUTHORIZED
            self._forget_port(port_id)
        if self.mab_enabled(port_id) and port_id not in self._mab:
            settings = self._mab_config[port_id]
            if settings is not None:
                self._mab[port_id] = MabSession(*settings)
            elif self._radius is not None:
                self._mab[port_id] = MabSession(*self._radius, timeout=30)

    def set_dot1x_state(self, port_id: str, state: Dot1xState) -> None:
        if self.dot1x_state(port_id) is None:
            raise ValueError(f"802.1X is disabled on {port_id}")
        self._exchanges.pop(port_id, None)
        self._dot1x[port_id] = Dot1xState(state)
        if (session := self._mab.get(port_id)) and not session.supplicant_present:
            session.reset()
        previous_vlan = self._session_vlans.pop(port_id, None)
        if previous_vlan is not None or self._dot1x[port_id] is Dot1xState.UNAUTHORIZED:
            self._forget_port(port_id)

    def _authorize_vlan(self, port_id: str, vlan_id: int | None) -> bool:
        if vlan_id is not None:
            if vlan_id not in self._vlans or self.port_vlans(port_id).trunk:
                return False
            self._session_vlans[port_id] = vlan_id
        self._dot1x[port_id] = Dot1xState.AUTHORIZED
        return True

    def apply_radius_reply(
        self, port_id: str, request: AccessRequest, reply: AccessAccept | AccessReject | None, secret: bytes
    ) -> bool:
        self.set_dot1x_state(port_id, Dot1xState.UNAUTHORIZED)
        return (
            isinstance(reply, AccessAccept)
            and reply.validates(request, secret)
            and self._authorize_vlan(port_id, reply.vlan_id)
        )

    def _receive_eapol(self, port: NetworkInterface, frame: EthernetFrame) -> dict[str, EthernetFrame]:
        source = port.mac_address or self._authenticator_mac
        if self._radius is None or frame.destination_mac not in (source, PAE_GROUP_MAC):
            return {}
        packet = frame.payload
        if isinstance(packet, EapolStart):
            self.set_dot1x_state(port.id, Dot1xState.UNAUTHORIZED)
            exchange = _EapExchange(frame.source_mac, randbelow(256))
            self._exchanges[port.id] = exchange
            reply = EapRequestIdentity(exchange.identifier)
        elif isinstance(packet, EapResponse):
            exchange = self._exchanges.get(port.id)
            if not exchange or (frame.source_mac, packet.identifier) != (exchange.client, exchange.identifier):
                return {}
            if not exchange.challenge and packet.eap_type == 1 and 1 <= len(packet.data) <= 253:
                exchange = _EapExchange(exchange.client, (packet.identifier + 1) % 256, packet.data, token_bytes(16))
                self._exchanges[port.id] = exchange
                reply = self._radius[0].eap_challenge(exchange.identifier, exchange.identity, exchange.challenge)
            else:
                self.set_dot1x_state(port.id, Dot1xState.UNAUTHORIZED)
                accepted = False
                if exchange.challenge:
                    server, secret = self._radius
                    request = server.eap_request(secret, exchange.identity, exchange.challenge, packet)
                    if request is not None:
                        accepted = self.apply_radius_reply(port.id, request, server.authenticate(request), secret)
                reply = EapSuccess(packet.identifier) if accepted else EapFailure(packet.identifier)
        else:
            return {}
        return {port.id: EthernetFrame(source, frame.source_mac, EAPOL_ETHERTYPE, reply)}

    def _advance_mab_session(self, port_id: str, session: MabSession, now: float) -> None:
        if session.expire(now):
            session.accepted = self._authorize_vlan(port_id, session.vlan_id)

    def configure_mab(self, port_id: str, server: RadiusServer, secret: bytes, timeout: float = 30) -> None:
        if self.dot1x_state(port_id) is None:
            raise ValueError(f"802.1X is disabled on {port_id}")
        session = MabSession(server, secret, timeout)
        self.disable_mab(port_id)
        self._mab_config[port_id] = (server, secret, timeout)
        self._mab[port_id] = session

    def disable_mab(self, port_id: str) -> None:
        self._port(port_id)
        self._mab_config.pop(port_id, None)
        session = self._mab.pop(port_id, None)
        if session and session.accepted and port_id in self._dot1x:
            self.set_dot1x_state(port_id, Dot1xState.UNAUTHORIZED)

    def advance_mab(self, now: float) -> None:
        for port_id, session in self._mab.items():
            if not self._can_forward(self._port(port_id)):
                if session.accepted:
                    self.set_dot1x_state(port_id, Dot1xState.UNAUTHORIZED)
                session.reset()
            else:
                self._advance_mab_session(port_id, session, now)

    @property
    def vlans(self) -> Mapping[int, str]:
        return MappingProxyType(self._vlans)

    @property
    def mac_table(self) -> Mapping[tuple[int, str], MacEntry]:
        return MappingProxyType(self._table)

    def add_vlan(self, vlan_id: int, name: str) -> None:
        if not 1 <= vlan_id <= 4094:
            raise ValueError("VLAN ID must be between 1 and 4094")
        self._vlans[vlan_id] = name

    def port_vlans(self, port_id: str) -> PortVlans:
        self._port(port_id)
        return self._port_vlans.get(port_id, _DEFAULT_ACCESS)

    def _effective_vlans(self, port_id: str) -> PortVlans:
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        if port_id in self._session_vlans:
            return replace(config, access_vlan=self._session_vlans[port_id])
        return config

    def port_security(self, port_id: str) -> PortSecurity:
        self._port(port_id)
        return self._port_security.get(port_id, _DEFAULT_SECURITY)

    def set_port_security(self, port_id: str, config: PortSecurity) -> None:
        self._port(port_id)
        previous = self._port_security.get(port_id, _DEFAULT_SECURITY)
        if config.enabled != previous.enabled:
            self._forget_port(port_id)
        if not config.enabled or not config.sticky:
            self._sticky = {key: owner for key, owner in self._sticky.items() if owner != port_id}
        self._port_security[port_id] = config

    def is_err_disabled(self, port_id: str) -> bool:
        return port_id in self._err_disabled

    def violation_count(self, port_id: str) -> int:
        return self._violations.get(port_id, 0)

    def clear_err_disabled(self, port_id: str) -> None:
        self._port(port_id)
        self._err_disabled.discard(port_id)

    def access_vlan(self, port_id: str) -> int | None:
        """Return the port's access VLAN, or None for a trunk."""
        config = self.port_vlans(port_id)
        return None if config.trunk else self._session_vlans.get(port_id, config.access_vlan)

    def set_access_vlan(self, port_id: str, vlan_id: int) -> None:
        self._port(port_id)
        if vlan_id not in self._vlans:
            raise ValueError(f"Unknown VLAN: {vlan_id}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=False, access_vlan=vlan_id))

    def set_native_vlan(self, port_id: str, vlan_id: int) -> None:
        config = self.port_vlans(port_id)
        if vlan_id not in self._vlans:
            raise ValueError(f"Unknown VLAN: {vlan_id}")
        self._set_port_vlans(port_id, replace(config, native_vlan=vlan_id))

    def set_trunk_mode(self, port_id: str, enabled: bool) -> None:
        self._port(port_id)
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=enabled))

    def set_trunk_allowed(self, port_id: str, vlans: frozenset[int] | None) -> None:
        self._port(port_id)
        if vlans is not None and (unknown := vlans - self._vlans.keys()):
            raise ValueError(f"Unknown VLAN: {min(unknown)}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk_allowed=vlans))

    def set_trunk(self, port_id: str, allowed_vlans: Iterable[int], native_vlan: int = 1) -> None:
        self._port(port_id)
        allowed = frozenset(allowed_vlans)
        unknown = (allowed | {native_vlan}) - self._vlans.keys()
        if unknown:
            raise ValueError(f"Unknown VLAN: {min(unknown)}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=True, native_vlan=native_vlan, trunk_allowed=allowed))

    def _set_port_vlans(self, port_id: str, config: PortVlans) -> None:
        old = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        if old != config:
            if config.trunk and port_id in self._session_vlans:
                self.set_dot1x_state(port_id, Dot1xState.UNAUTHORIZED)
            if old.trunk or config.trunk or old.access_vlan != config.access_vlan:
                self._forget_port(port_id)
            self._port_vlans[port_id] = config

    def _forget_port(self, port_id: str) -> None:
        self.dhcp_snooping.forget_port(port_id)
        self._table = {key: entry for key, entry in self._table.items() if entry.port_id != port_id}

    def stp_state(self, port_id: str) -> StpState:
        self._port(port_id)
        return StpState.BLOCKING if port_id in self._blocked_ports else StpState.FORWARDING

    def set_stp_state(self, port_id: str, state: StpState) -> None:
        self._port(port_id)
        if StpState(state) is StpState.BLOCKING:
            self._blocked_ports.add(port_id)
            self._forget_port(port_id)
        else:
            self._blocked_ports.discard(port_id)

    def _can_forward(self, port: NetworkInterface) -> bool:
        return port.admin_up and port.link_up and port.id not in self._blocked_ports and not self.is_err_disabled(port.id)

    def age(self, now: float) -> None:
        self._table = {
            key: entry for key, entry in self._table.items()
            if self._sticky.get(key) == entry.port_id or now - entry.last_seen < self.aging_seconds
        }

    def _port(self, port_id: str) -> NetworkInterface:
        for port in self.device.interfaces:
            if port.id == port_id:
                return port
        raise ValueError(f"Unknown switch port: {port_id}")

    def learn(self, frame: EthernetFrame, port_id: str, now: float) -> None:
        self._port(port_id)
        if port_id in self._blocked_ports or self.is_err_disabled(port_id):
            return
        session = self._mab.get(port_id)
        if session and session.accepted and session.mac != frame.source_mac:
            return
        if port_id in self._dot1x and (
            self._dot1x[port_id] is Dot1xState.UNAUTHORIZED or frame.ethertype == EAPOL_ETHERTYPE
        ):
            return
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        if frame.vlan_id and port_id in self._session_vlans:
            return
        vlan_id = frame.vlan_id or self._session_vlans.get(port_id, config.untagged_vlan)
        if config.trunk and (vlan_id not in self._vlans or not config.carries(vlan_id)):
            return
        self._learn_source(frame, port_id, now, vlan_id)

    def _learn_source(self, frame: EthernetFrame, port_id: str, now: float, vlan_id: int) -> bool:
        self.age(now)
        mac = frame.source_mac
        security = self._port_security.get(port_id, _DEFAULT_SECURITY)
        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            return not security.enabled
        key = (vlan_id, mac)
        entry = self._table.get(key)
        owner = self._sticky.get(key)
        if owner is None and entry and self._port_security.get(entry.port_id, _DEFAULT_SECURITY).enabled:
            owner = entry.port_id
        if not security.enabled and owner not in (None, port_id):
            return False
        if security.enabled:
            known = {address for (_, address), entry in self._table.items() if entry.port_id == port_id}
            known.update(address for (_, address), owner in self._sticky.items() if owner == port_id)
            if owner not in (None, port_id) or (mac not in known and len(known) >= security.max_mac):
                self.management.log(4, f"Port security violation on {port_id}")
                self._violations[port_id] = self.violation_count(port_id) + 1
                if security.violation_mode is ViolationMode.SHUTDOWN:
                    self.management.link_state(port_id, False, now)
                    self._err_disabled.add(port_id)
                    self._forget_port(port_id)
                return False
            if security.sticky:
                self._sticky[key] = port_id
        self._table[key] = MacEntry(port_id, now)
        return True

    def forward(self, frame: EthernetFrame, ingress_id: str, now: float) -> tuple[str, ...]:
        """Return the egress ports for a frame received on ingress_id."""
        return tuple(self.forward_frames(frame, ingress_id, now))

    def forward_frames(self, frame: EthernetFrame, ingress_id: str, now: float) -> dict[str, EthernetFrame]:
        ingress = self._port(ingress_id)
        if self.span.is_destination(ingress_id) or not ingress.link_up or not ingress.admin_up or self.is_err_disabled(ingress_id):
            return {}
        multicast = bool(int(frame.destination_mac[:2], 16) & 1)
        self.management.count(ingress_id, inbound=True, multicast=multicast)
        self.span.observe(ingress_id, SpanDirection.RX, frame)
        outgoing = self._forward_frames(frame, ingress, now)
        for port, transmitted in outgoing.items():
            self.management.count(port, inbound=False, multicast=bool(int(transmitted.destination_mac[:2], 16) & 1))
            self.span.observe(port, SpanDirection.TX, transmitted)
        return outgoing

    def _forward_frames(self, frame: EthernetFrame, ingress: NetworkInterface, now: float) -> dict[str, EthernetFrame]:
        ingress_id = ingress.id
        config = self._port_vlans.get(ingress_id, _DEFAULT_ACCESS)
        if not self._can_forward(ingress):
            return {}
        channels = self.port_channels
        ingress_group = channels.group(ingress_id)
        if frame.ethertype == LACP_ETHERTYPE and isinstance(frame.payload, LacpPdu):
            if frame.destination_mac == LACP_GROUP_MAC and frame.vlan_id is None:
                channels.receive(ingress_id, frame.payload, now)
            return {}
        if ingress_group is not None and channels.state(ingress_id, now) != MemberState.BUNDLED:
            return {}
        if frame.vlan_id and not config.trunk:
            return {}
        vlan_id = frame.vlan_id or config.untagged_vlan
        if vlan_id not in self._vlans or not config.carries(vlan_id):
            return {}
        if ingress_id in self._dot1x:
            session = self._mab.get(ingress_id)
            if frame.ethertype == EAPOL_ETHERTYPE:
                if session:
                    if session.accepted:
                        self.set_dot1x_state(ingress_id, Dot1xState.UNAUTHORIZED)
                    session.reset()
                    session.supplicant_present = True
                if self.on_eapol is not None:
                    self.on_eapol(ingress_id, frame)
                    return {}
                return self._receive_eapol(ingress, frame)
            if session:
                mac = frame.source_mac
                if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
                    return {}
                if session.accepted and session.mac != mac:
                    self.set_dot1x_state(ingress_id, Dot1xState.UNAUTHORIZED)
                if self._dot1x[ingress_id] is Dot1xState.UNAUTHORIZED:
                    session.observe(mac, now)
                    self._advance_mab_session(ingress_id, session, now)
            if self._dot1x[ingress_id] is Dot1xState.UNAUTHORIZED:
                return {}
        vlan_id = self._session_vlans.get(ingress_id, vlan_id)
        violation = self.dai.inspect(frame, ingress_id, vlan_id, now)
        if violation is not None:
            self.management.log(4, f"ARP inspection drop on {ingress_id}: {violation}")
            if violation is DaiDrop.RATE:
                self.management.link_state(ingress_id, False, now)
                self._err_disabled.add(ingress_id)
                self._forget_port(ingress_id)
            return {}
        dhcp = self.dhcp_snooping.message(frame, vlan_id)
        if dhcp is not None and not self.dhcp_snooping.allows(dhcp, ingress_id, frame.source_mac, now):
            self.management.log(4, f"DHCP snooping drop on {ingress_id}")
            return {}
        if not self._learn_source(frame, ingress_id, now, vlan_id):
            return {}
        destination = self._table.get((vlan_id, frame.destination_mac))
        destination_group = channels.group(destination.port_id) if destination else None
        outgoing = {}
        for port in self.device.interfaces:
            group = channels.group(port.id)
            if group is not None and (group == ingress_group or channels.state(port.id, now) != MemberState.BUNDLED):
                continue
            if port.id == ingress_id or self.span.is_destination(port.id) or not self._can_forward(port):
                continue
            if self._dot1x.get(port.id) is Dot1xState.UNAUTHORIZED:
                continue
            if destination is not None and port.id != destination.port_id and (group is None or group != destination_group):
                continue
            egress = self._effective_vlans(port.id)
            if egress.carries(vlan_id):
                tag = None if vlan_id == egress.untagged_vlan else vlan_id
                outgoing[port.id] = frame if tag == frame.vlan_id else replace(frame, vlan_id=tag)
        channels.select(outgoing, frame, vlan_id)
        if dhcp is not None:
            self.dhcp_snooping.forwarded(dhcp, vlan_id, ingress_id, outgoing, now)
        return outgoing

    def lookup(self, mac: str, now: float, vlan_id: int | None = None) -> str | None:
        self.age(now)
        entry = self._table.get((1 if vlan_id is None else vlan_id, normalize_mac(mac)))
        return entry.port_id if entry is not None else None
