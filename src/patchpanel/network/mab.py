from dataclasses import dataclass, field
from math import isfinite
from secrets import randbelow

from patchpanel.network.radius import RadiusServer, mab_request
from patchpanel.packets.radius import AccessAccept


@dataclass
class MabSession:
    server: RadiusServer
    secret: bytes = field(repr=False)
    timeout: float
    mac: str | None = field(default=None, init=False)
    deadline: float | None = field(default=None, init=False)
    accepted: bool = field(default=False, init=False)
    vlan_id: int | None = field(default=None, init=False)
    supplicant_present: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if not isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("MAB timeout must be finite and positive")
        if not self.secret:
            raise ValueError("MAB requires a RADIUS shared secret")

    def reset(self) -> None:
        self.vlan_id = None
        self.mac = self.deadline = None
        self.accepted = self.supplicant_present = False

    def observe(self, mac: str, now: float) -> None:
        if not self.supplicant_present and mac != self.mac:
            self.mac = mac
            self.deadline = now + self.timeout
            self.accepted = False

    def expire(self, now: float) -> bool:
        if self.mac is None or self.deadline is None or now < self.deadline:
            return False
        self.deadline = None
        request = mab_request(randbelow(256), self.secret, self.mac)
        reply = self.server.authenticate(request)
        self.accepted = isinstance(reply, AccessAccept) and reply.validates(request, self.secret)
        self.vlan_id = reply.vlan_id if self.accepted else None
        return self.accepted
