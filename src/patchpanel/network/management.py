from collections import Counter, deque
from ipaddress import IPv4Address

from patchpanel.network.vty import VtyAccess
from patchpanel.core.world import PhysicalDevice
from patchpanel.packets.frame import UdpDatagram
from patchpanel.packets.snmp import SNMP_PORT, SNMP_TRAP_PORT, Oid, SnmpGet, SnmpResponse, SnmpTrap, VarBind
from patchpanel.packets.syslog import SYSLOG_PORT, SyslogMessage

SEVERITIES = ("emergencies", "alerts", "critical", "errors", "warnings", "notifications", "informational", "debugging")
IF_ENTRY = (1, 3, 6, 1, 2, 1, 2, 2, 1)
SNMP_TRAPS = (1, 3, 6, 1, 6, 3, 1, 1, 5)


class ManagementAgent:
    def __init__(self, device: PhysicalDevice) -> None:
        self.device = device
        self.vty = VtyAccess()
        self.log_hosts: set[IPv4Address] = set()
        self.log_level = 6
        self.logs: deque[SyslogMessage] = deque(maxlen=256)
        self.communities: dict[str, str] = {}
        self.trap_hosts: dict[IPv4Address, str] = {}
        self.outbox: deque[tuple[IPv4Address, UdpDatagram]] = deque()
        self._indices = {port.id: index for index, port in enumerate(device.interfaces, 1)}
        self._up = {port.id: port.admin_up and port.link_up for port in device.interfaces}
        self._counts: Counter[tuple[int, int]] = Counter()
        self._trap_id = 0

    def log(self, severity: int, text: str) -> None:
        message = SyslogMessage(self.device.id, 23, severity, text)
        self.logs.append(message)
        if severity <= self.log_level:
            for host in sorted(self.log_hosts):
                self.outbox.append((host, UdpDatagram(SYSLOG_PORT, SYSLOG_PORT, message)))

    def link_state(self, port: str, up: bool, now: float) -> None:
        if self._up[port] == up:
            return
        self._up[port] = up
        self.log(5, f"Interface {port} changed state to {'up' if up else 'down'}")
        index = self._indices[port]
        self._trap_id = (self._trap_id + 1) % (1 << 31)
        for host, community in self.trap_hosts.items():
            trap = SnmpTrap(community, self._trap_id, int(now * 100) % (1 << 32), SNMP_TRAPS + (4 if up else 3,),
                            (VarBind(IF_ENTRY + (1, index), index), VarBind(IF_ENTRY + (8, index), 1 if up else 2)))
            self.outbox.append((host, UdpDatagram(SNMP_PORT, SNMP_TRAP_PORT, trap)))

    def count(self, port: str, *, inbound: bool, multicast: bool) -> None:
        column = (11 if inbound else 17) + int(multicast)
        self._counts[column, self._indices[port]] += 1

    def packet_count(self, port: str) -> int:
        index = self._indices[port]
        return sum(self._counts[column, index] for column in (11, 12, 17, 18))

    def _value(self, oid: Oid) -> int | str | None:
        if oid[:-2] != IF_ENTRY:
            return None
        column, index = oid[-2:]
        if not 1 <= index <= len(self.device.interfaces):
            return None
        port = self.device.interfaces[index - 1]
        if column in (11, 12, 17, 18):
            return self._counts[column, index] % (1 << 32)
        return {1: index, 2: port.id, 7: 1 if port.admin_up else 2, 8: 1 if self._up[port.id] else 2}.get(column)

    def receive(self, source: IPv4Address, datagram: UdpDatagram) -> None:
        request = datagram.data
        if datagram.destination_port != SNMP_PORT or not isinstance(request, SnmpGet):
            return
        if request.community not in self.communities:
            return
        bindings = tuple(VarBind(oid, self._value(oid)) for oid in request.oids)
        reply = SnmpResponse(request.community, request.request_id, bindings)
        self.outbox.append((source, UdpDatagram(SNMP_PORT, datagram.source_port, reply)))
