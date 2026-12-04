from collections.abc import Collection
from dataclasses import dataclass, field
from enum import StrEnum
from ipaddress import IPv4Address, IPv4Network

from patchpanel.packets.bgp import BgpKeepalive, BgpMessage, BgpNotification, BgpOpen, BgpUpdate


class BgpState(StrEnum):
    IDLE = "Idle"
    CONNECT = "Connect"
    ACTIVE = "Active"
    OPEN_SENT = "OpenSent"
    OPEN_CONFIRM = "OpenConfirm"
    ESTABLISHED = "Established"


@dataclass
class BgpNeighbor:
    remote_as: int
    state: BgpState = BgpState.IDLE
    received: dict[IPv4Network, tuple[int, ...]] = field(default_factory=dict)
    advertised: dict[IPv4Network, tuple[int, ...]] = field(default_factory=dict)

    def reset(self) -> None:
        self.state = BgpState.IDLE
        self.received.clear()
        self.advertised.clear()


@dataclass(frozen=True)
class BgpPath:
    next_hop: IPv4Address
    as_path: tuple[int, ...]


class Bgp:
    def __init__(self, local_as: int) -> None:
        if not 1 <= local_as <= 0xFFFFFFFF:
            raise ValueError("Invalid local AS number")
        self.local_as = local_as
        self.networks: set[IPv4Network] = set()
        self.neighbors: dict[IPv4Address, BgpNeighbor] = {}

    def add_neighbor(self, address: IPv4Address, remote_as: int) -> None:
        if not 1 <= remote_as <= 0xFFFFFFFF or remote_as == self.local_as:
            raise ValueError("An eBGP neighbor requires a distinct valid AS number")
        current = self.neighbors.get(address)
        if current is None or current.remote_as != remote_as:
            self.neighbors[address] = BgpNeighbor(remote_as)

    def start(self, peer: IPv4Address) -> None:
        neighbor = self.neighbors[peer]
        if neighbor.state in (BgpState.IDLE, BgpState.ACTIVE):
            neighbor.state = BgpState.CONNECT

    def transport_ready(self, peer: IPv4Address, router_id: IPv4Address) -> BgpOpen:
        neighbor = self.neighbors[peer]
        if neighbor.state != BgpState.CONNECT:
            raise ValueError("BGP connection has not been started")
        neighbor.state = BgpState.OPEN_SENT
        return BgpOpen(self.local_as, router_id, 0)

    def transport_lost(self, peer: IPv4Address) -> None:
        neighbor = self.neighbors[peer]
        neighbor.reset()
        neighbor.state = BgpState.ACTIVE

    def receive(self, peer: IPv4Address, message: BgpMessage) -> BgpKeepalive | BgpNotification | None:
        neighbor = self.neighbors[peer]
        if isinstance(message, BgpNotification):
            neighbor.reset()
            return None
        if isinstance(message, BgpOpen) and neighbor.state == BgpState.OPEN_SENT:
            if message.autonomous_system != neighbor.remote_as:
                neighbor.reset()
                return BgpNotification(2, 2)
            neighbor.state = BgpState.OPEN_CONFIRM
            return BgpKeepalive()
        if isinstance(message, BgpKeepalive) and neighbor.state in (BgpState.OPEN_CONFIRM, BgpState.ESTABLISHED):
            neighbor.state = BgpState.ESTABLISHED
            return None
        if isinstance(message, BgpUpdate) and neighbor.state == BgpState.ESTABLISHED:
            for prefix in message.withdrawn:
                neighbor.received.pop(prefix, None)
            for prefix in message.announced:
                if message.as_path[:1] == (neighbor.remote_as,) and self.local_as not in message.as_path:
                    neighbor.received[prefix] = message.as_path
                else:
                    neighbor.received.pop(prefix, None)
            return None
        neighbor.reset()
        return BgpNotification(5, 0)

    def best_paths(self, reachable: Collection[IPv4Address]) -> dict[IPv4Network, BgpPath]:
        best: dict[IPv4Network, BgpPath] = {}
        for address, neighbor in sorted(self.neighbors.items()):
            if neighbor.state == BgpState.ESTABLISHED and address in reachable:
                for prefix, path in neighbor.received.items():
                    if prefix not in best or len(path) < len(best[prefix].as_path):
                        best[prefix] = BgpPath(address, path)
        return best

    def updates(
        self, peer: IPv4Address, local_address: IPv4Address, installed: Collection[IPv4Network],
        reachable: Collection[IPv4Address],
    ) -> tuple[BgpUpdate, ...]:
        neighbor = self.neighbors[peer]
        if neighbor.state != BgpState.ESTABLISHED or peer not in reachable:
            return ()
        desired = {
            prefix: (self.local_as, *path.as_path) for prefix, path in self.best_paths(reachable).items()
            if neighbor.remote_as not in path.as_path
        }
        desired.update((prefix, (self.local_as,)) for prefix in self.networks.intersection(installed))
        removed = tuple(sorted(neighbor.advertised.keys() - desired.keys()))
        changes = [BgpUpdate(withdrawn=removed)] if removed else []
        changes.extend(BgpUpdate((prefix,), as_path=path, next_hop=local_address)
                       for prefix, path in sorted(desired.items()) if neighbor.advertised.get(prefix) != path)
        neighbor.advertised = desired
        return tuple(changes)
