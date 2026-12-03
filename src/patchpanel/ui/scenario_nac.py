from functools import partial
from time import monotonic

import msgspec

from patchpanel.ad.auth import AuthenticationService
from patchpanel.ad.domain import Domain
from patchpanel.core.events import PortRef
from patchpanel.network.host import SupplicantConfig
from patchpanel.network.radius import RadiusServer
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame
from patchpanel.ui.linux_console import host_state
from patchpanel.ui.room_map import RoomMap


class NacSettings(msgspec.Struct, forbid_unknown_fields=True):
    domain: str
    users: dict[str, str]
    secret: str
    switches: list[str]
    user_vlans: dict[str, int]
    supplicants: dict[str, dict[str, SupplicantConfig]]
    mac_whitelist: list[str] = msgspec.field(default_factory=list)


def configure_nac(layout: RoomMap, settings: NacSettings) -> None:
    domain = Domain(settings.domain)
    for name, password in settings.users.items():
        domain.add_user(name, password)
    auth = AuthenticationService(domain)
    secret = settings.secret.encode()
    radius = RadiusServer(secret, directory=auth, user_vlans=settings.user_vlans, mac_whitelist=settings.mac_whitelist)
    layout.domains.append(domain)
    for name in settings.switches:
        device = layout.ios_devices[name].device
        layout.ios_devices[name] = Switch(device, radius=(radius, secret))

    def exchange(source: PortRef, frame: EthernetFrame) -> EthernetFrame | None:
        wiring = layout.world.cabling
        peer = wiring.transmit(source, frame)
        if peer is None:
            return None
        switch = layout.ios_devices.get(peer.owner_id)
        if switch is None or peer.port_id is None:
            return None
        reply = switch.forward_frames(frame, peer.port_id, monotonic()).get(peer.port_id)
        return reply if reply is not None and wiring.transmit(peer, reply) == source else None

    for name, profiles in settings.supplicants.items():
        if not any(device.id == name for device in layout.world.devices):
            raise ValueError(f"Unknown supplicant host: {name}")
        state = host_state(layout, name)
        state.directory = auth
        for port, profile in profiles.items():
            nic, prefix = state.interfaces[port]
            nic.supplicant = profile
            source = PortRef(name, port)
            state.attach_interface(nic, prefix, partial(exchange, source))
