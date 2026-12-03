from secrets import token_urlsafe
from time import monotonic

import msgspec

from patchpanel.ad.domain import Domain
from patchpanel.core.events import PortRef
from patchpanel.packets.arp import ArpRequest
from patchpanel.packets.frame import EthernetFrame
from patchpanel.ui.room_map import RoomMap


class IncidentSettings(msgspec.Struct, forbid_unknown_fields=True):
    domain: str
    privileged_group: str
    account: str
    source: PortRef
    observer: PortRef


def load_incident(layout: RoomMap, settings: IncidentSettings) -> None:
    domain = Domain(settings.domain)
    domain.add_user(settings.account, token_urlsafe())
    domain.add_group(settings.privileged_group, privileged=True)
    domain.add_member(settings.privileged_group, settings.account)
    layout.domains.append(domain)

    source = layout.linux_hosts[settings.source.owner_id]
    observer = layout.linux_hosts[settings.observer.owner_id]
    sender, _ = source.interfaces[settings.source.port_id]
    receiver, _ = observer.interfaces[settings.observer.port_id]
    if sender.address is None or receiver.address is None:
        raise ValueError("Incident capture endpoints require IPv4 addresses")
    request = ArpRequest(sender.address, sender.mac, receiver.address)
    frame = EthernetFrame(sender.mac, "ff:ff:ff:ff:ff:ff", 0x0806, request)
    wiring = layout.world.cabling
    ingress = wiring.transmit(settings.source, frame)
    egress = layout.world.cabling.trace_path(settings.observer)[-1]
    if ingress is None:
        raise ValueError("Incident source link is down")
    switch = layout.ios_devices.get(ingress.owner_id)
    if switch is None or ingress.owner_id != egress.owner_id or ingress.port_id is None:
        raise ValueError("Incident endpoints must share an access switch")
    forwarded = switch.forward_frames(frame, ingress.port_id, monotonic())
    if egress.port_id not in forwarded:
        raise ValueError("Incident frame did not reach the observer")
    outgoing = forwarded[egress.port_id]
    if wiring.transmit(egress, outgoing) != settings.observer:
        raise ValueError("Incident observer link is down")
    observer.captures[settings.observer.port_id].record(settings.observer, outgoing)
