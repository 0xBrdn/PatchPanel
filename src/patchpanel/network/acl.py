from dataclasses import dataclass
from enum import StrEnum
from ipaddress import IPv4Network

from patchpanel.packets.frame import L3Payload, L4Payload


class AclAction(StrEnum):
    PERMIT = "permit"
    DENY = "deny"


@dataclass(frozen=True)
class StandardRule:
    action: AclAction
    source: IPv4Network = IPv4Network("0.0.0.0/0")

    def __post_init__(self) -> None:
        object.__setattr__(self, "action", AclAction(self.action))
        object.__setattr__(self, "source", IPv4Network(self.source))

    def matches(self, packet: L3Payload) -> bool:
        return packet.source_ip in self.source


@dataclass(frozen=True, kw_only=True)
class ExtendedRule(StandardRule):
    destination: IPv4Network = IPv4Network("0.0.0.0/0")
    protocol: int | None = None
    source_port: int | None = None
    destination_port: int | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "destination", IPv4Network(self.destination))
        if self.protocol is not None and (type(self.protocol) is not int or not 0 <= self.protocol <= 255):
            raise ValueError("IP protocol must be an integer between 0 and 255")
        for port in (self.source_port, self.destination_port):
            if port is not None:
                if self.protocol not in (6, 17):
                    raise ValueError("Port matching requires TCP or UDP")
                if type(port) is not int or not 0 <= port <= 65535:
                    raise ValueError("Transport port must be an integer between 0 and 65535")

    def matches(self, packet: L3Payload) -> bool:
        if not super().matches(packet) or packet.destination_ip not in self.destination:
            return False
        if self.protocol is not None and self.protocol != packet.protocol:
            return False
        if self.source_port is None and self.destination_port is None:
            return True
        transport = packet.payload
        return (
            isinstance(transport, L4Payload)
            and (self.source_port is None or self.source_port == transport.source_port)
            and (self.destination_port is None or self.destination_port == transport.destination_port)
        )


@dataclass(frozen=True)
class IPv4Acl:
    rules: tuple[StandardRule, ...] = ()

    def evaluate(self, packet: L3Payload) -> AclAction:
        for rule in self.rules:
            if rule.matches(packet):
                return rule.action
        return AclAction.DENY
