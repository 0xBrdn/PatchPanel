from base64 import b64encode
from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from ipaddress import IPv4Address

from patchpanel.cli.linux.state import ListeningSocket, Service, ShellState
from patchpanel.cli.linux.web import WebEndpoint
from patchpanel.packets.http_tls import Certificate, HttpRequest, HttpResponse
from patchpanel.core.cabling import Cabling, PortRef
from patchpanel.core.world import PhysicalDevice
from patchpanel.network.host import HostNic
from patchpanel.network.switch import Switch


class CameraNetwork:
    """Management endpoint on a camera's untagged Ethernet uplink."""

    def __init__(
        self, device: PhysicalDevice, interface_id: str, address: IPv4Address, *,
        vlan_id: int, poe_port: PortRef, admin_port: int = 443, default_credentials: bool = True,
    ) -> None:
        if type(vlan_id) is not int or not 1 <= vlan_id <= 4094:
            raise ValueError("Camera VLAN must be between 1 and 4094")
        if not poe_port.port_id or not poe_port.owner_id:
            raise ValueError("Camera PoE uplink requires a switch and port ID")
        if type(admin_port) is not int or not 1 <= admin_port <= 65535:
            raise ValueError("Camera web admin port must be between 1 and 65535")
        interface = next((nic for nic in device.interfaces if nic.id == interface_id), None)
        if interface is None:
            raise ValueError(f"Unknown camera interface on {device.id}: {interface_id}")
        self.device = device
        self.nic = HostNic(interface, IPv4Address(address))
        self.vlan_id = vlan_id
        self.poe_port = poe_port
        self.default_credentials = default_credentials
        listener = ListeningSocket("tcp", IPv4Address(address), admin_port, "camera-web", 1)
        self.web_admin = Service("Camera web administration", active=True, listeners=(listener,))

    def register_admin_page(
        self, host: ShellState, cabling: Cabling, switch: Switch, *, username: str, password: str
    ) -> None:
        authorization = b"Basic " + b64encode(f"{username}:{password}".encode())
        def handle(request: HttpRequest) -> HttpResponse:
            if request.target.partition("?")[0] not in ("/", "/admin"):
                return HttpResponse(404, body=b"Not found\n", encrypted=request.encrypted)
            if not any(name.lower() == "authorization" and compare_digest(value.encode(), authorization)
                       for name, value in request.headers):
                return HttpResponse(401, (("WWW-Authenticate", 'Basic realm="Camera"'),),
                                    b"Authentication required\n", request.encrypted)
            return HttpResponse(200, body=f"Camera administration: {self.device.id}\n".encode(), encrypted=request.encrypted)

        name = self.device.id.lower()
        address = str(self.nic.address)
        port = self.web_admin.listeners[0].port
        now = datetime.now(UTC)
        certificate = Certificate(name, name, now, now + timedelta(days=365), (name, address))
        endpoint = WebEndpoint(handle, certificate if port != 80 else None,
                               lambda: self.web_admin_available(cabling, switch))
        for alias in (name, address):
            host.web_endpoints[alias, port] = endpoint

    def connected(self, cabling: Cabling, switch: Switch) -> bool:
        interface = self.nic.interface
        if not interface.link_up or not interface.admin_up:
            return False
        path = cabling.trace_path(PortRef(self.device.id, interface.id))
        return (path[-1] == self.poe_port and switch.device.id == self.poe_port.owner_id
                and switch.access_vlan(self.poe_port.port_id) == self.vlan_id)

    def web_admin_available(self, cabling: Cabling, switch: Switch) -> bool:
        return self.web_admin.active and self.connected(cabling, switch)
