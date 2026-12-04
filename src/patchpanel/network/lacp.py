from collections.abc import Callable, Iterable
from enum import StrEnum
from zlib import crc32

from patchpanel.packets.frame import EthernetFrame
from patchpanel.packets.lacp import LACP_ETHERTYPE, LACP_GROUP_MAC, LacpPdu, LacpPortInfo, LacpState


class ChannelMode(StrEnum):
    ACTIVE = "active"
    PASSIVE = "passive"
    ON = "on"


class MemberState(StrEnum):
    DOWN = "down"
    WAITING = "waiting"
    BUNDLED = "bundled"


class PortChannels:
    def __init__(self, system_mac: str, ports: Iterable[str], available: Callable[[str], bool]) -> None:
        self.system_mac = system_mac
        self._numbers = {port: index for index, port in enumerate(ports, 1)}
        self._available = available
        self._interfaces: dict[int, bool] = {}
        self._groups: dict[str, int] = {}
        self._modes: dict[str, ChannelMode] = {}
        self._peers: dict[str, tuple[LacpPdu, float]] = {}

    def configure(self, port: str, group: int | None, mode: ChannelMode = ChannelMode.ACTIVE) -> None:
        if port not in self._numbers:
            raise ValueError(f"Unknown switch port: {port}")
        mode = ChannelMode(mode)
        if group is not None and not 1 <= group <= 65535:
            raise ValueError("Channel group must be between 1 and 65535")
        if group is not None and any(
            key == group and member != port and (self._modes[member] == ChannelMode.ON) != (mode == ChannelMode.ON)
            for member, key in self._groups.items()
        ):
            raise ValueError("Static and negotiated members cannot share a channel")
        if self._groups.get(port) == group and self._modes.get(port) == mode:
            return
        self._peers.pop(port, None)
        if group is None:
            self._groups.pop(port, None)
            self._modes.pop(port, None)
        else:
            self._interfaces.setdefault(group, True)
            self._groups[port] = group
            self._modes[port] = mode

    def ensure_interface(self, group: int) -> None:
        if not 1 <= group <= 65535:
            raise ValueError("Channel group must be between 1 and 65535")
        self._interfaces.setdefault(group, True)

    def groups(self) -> tuple[int, ...]:
        return tuple(sorted(self._interfaces))

    def mode(self, port: str) -> ChannelMode | None:
        return self._modes.get(port)

    def admin_up(self, group: int) -> bool:
        return self._interfaces[group]

    def set_admin_up(self, group: int, enabled: bool) -> None:
        self.ensure_interface(group)
        self._interfaces[group] = enabled
        if not enabled:
            for port, member_group in self._groups.items():
                if member_group == group:
                    self._peers.pop(port, None)

    def group(self, port: str) -> int | None:
        return self._groups.get(port)

    def receive(self, port: str, pdu: LacpPdu, now: float) -> None:
        if port in self._groups and self.admin_up(self._groups[port]) and self._modes[port] != ChannelMode.ON:
            self._peers[port] = pdu, now + 90

    def _peer(self, port: str, now: float) -> LacpPdu | None:
        if not self._available(port):
            self._peers.pop(port, None)
            return None
        entry = self._peers.get(port)
        return entry[0] if entry and now < entry[1] else None

    def advertisement(self, port: str, now: float) -> EthernetFrame | None:
        peer = self._peer(port, now)
        mode = self._modes.get(port)
        if mode in (None, ChannelMode.ON) or not self.admin_up(self._groups[port]):
            return None
        if not self._available(port) or (mode == ChannelMode.PASSIVE and not peer):
            return None
        state = LacpState.AGGREGATION
        if mode == ChannelMode.ACTIVE:
            state |= LacpState.ACTIVITY
        partner = peer.actor if peer else LacpPortInfo("00:00:00:00:00:00", 0, 0, LacpState.DEFAULTED)
        if peer and partner.state & LacpState.AGGREGATION:
            state |= LacpState.SYNCHRONIZATION
            if self.state(port, now) == MemberState.BUNDLED:
                state |= LacpState.COLLECTING | LacpState.DISTRIBUTING
        actor = LacpPortInfo(self.system_mac, self._groups[port], self._numbers[port], state)
        return EthernetFrame(self.system_mac, LACP_GROUP_MAC, LACP_ETHERTYPE, LacpPdu(actor, partner))

    def _partner_key(self, port: str, now: float) -> tuple[str, int] | None:
        peer = self._peer(port, now)
        if peer is None:
            return None
        actor, partner = peer.actor, peer.partner
        required = LacpState.AGGREGATION | LacpState.SYNCHRONIZATION
        if actor.system_mac == self.system_mac or actor.state & required != required:
            return None
        if self._modes[port] == ChannelMode.PASSIVE and not actor.state & LacpState.ACTIVITY:
            return None
        if (partner.system_mac, partner.key, partner.port) != (self.system_mac, self._groups[port], self._numbers[port]):
            return None
        return actor.system_mac, actor.key

    def state(self, port: str, now: float) -> MemberState:
        if not self.admin_up(self._groups[port]) or not self._available(port):
            self._peers.pop(port, None)
            return MemberState.DOWN
        if self._modes[port] == ChannelMode.ON:
            return MemberState.BUNDLED
        key = self._partner_key(port, now)
        if key:
            for member, group in sorted(self._groups.items()):
                if group == self._groups[port] and (selected := self._partner_key(member, now)):
                    if selected == key:
                        return MemberState.BUNDLED
                    break
        return MemberState.WAITING

    def select(self, outgoing: dict[str, EthernetFrame], frame: EthernetFrame, vlan: int) -> None:
        groups: dict[int, list[str]] = {}
        for port in outgoing:
            if (group := self.group(port)) is not None:
                groups.setdefault(group, []).append(port)
        if groups:
            key = bytes.fromhex((frame.source_mac + frame.destination_mac).replace(":", "")) + vlan.to_bytes(2)
            flow_hash = crc32(key)
            for members in groups.values():
                chosen = sorted(members)[flow_hash % len(members)]
                for port in members:
                    if port != chosen:
                        del outgoing[port]
