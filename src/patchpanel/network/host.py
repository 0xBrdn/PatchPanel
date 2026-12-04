from collections.abc import Callable
from dataclasses import dataclass, field
from ipaddress import IPv4Address

from patchpanel.ad.domain import PasswordHash
from patchpanel.core.world import NetworkInterface
from patchpanel.network.iptables import Chain, IpTables, Verdict, rejection
from patchpanel.network.radius import chap_proof
from patchpanel.packets.eapol import (
    EAPOL_ETHERTYPE, PAE_GROUP_MAC, EapDirectoryChallenge, EapolStart, EapRequestIdentity, EapRequestMd5, EapResponse,
)
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload, UdpDatagram
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest


_BROADCAST_MAC = "ff:ff:ff:ff:ff:ff"
_BROADCAST_IP = IPv4Address("255.255.255.255")
_UNSPECIFIED = IPv4Address("0.0.0.0")


@dataclass(frozen=True)
class SupplicantConfig:
    username: str
    password: str = field(repr=False)
    eap_method: str | None = None


class HostNic:
    def __init__(
        self, interface: NetworkInterface, address: IPv4Address | None = None, *,
        supplicant: SupplicantConfig | None = None,
    ) -> None:
        if interface.mac_address is None:
            raise ValueError("A host interface needs a MAC address")
        self.iptables: IpTables | None = None
        self.transit: Callable[[EthernetFrame], EthernetFrame | None] | None = None
        self.supplicant = supplicant
        self.interface = interface
        self.mac = interface.mac_address
        self.address = address
        self.arp_cache: dict[IPv4Address, str] = {}
        self.lease: DhcpAck | None = None
        self._transaction: int | None = None
        self._offer: DhcpOffer | None = None

    def start_dot1x(self) -> EthernetFrame | None:
        if self.supplicant is None or not self.interface.admin_up or not self.interface.link_up:
            return None
        return EthernetFrame(self.mac, PAE_GROUP_MAC, EAPOL_ETHERTYPE, EapolStart())

    def _receive_eapol(self, frame: EthernetFrame) -> EthernetFrame | None:
        if self.supplicant is None or frame.destination_mac not in (self.mac, PAE_GROUP_MAC):
            return None
        packet = frame.payload
        if isinstance(packet, EapRequestIdentity):
            response = EapResponse(packet.identifier, data=self.supplicant.username.encode())
        elif isinstance(packet, EapDirectoryChallenge) and self.supplicant.eap_method in (None, "SIM-AD"):
            proof = PasswordHash.challenge_response(self.supplicant.password, packet.salt, packet.challenge)
            response = EapResponse(packet.identifier, packet.eap_type, proof)
        elif isinstance(packet, EapRequestMd5) and self.supplicant.eap_method in (None, "MD5"):
            proof = chap_proof(packet.identifier, self.supplicant.password, packet.challenge)
            response = EapResponse(packet.identifier, packet.eap_type, bytes((16,)) + proof[1:])
        else:
            return None
        return EthernetFrame(self.mac, frame.source_mac, EAPOL_ETHERTYPE, response)

    def start_dhcp(self, transaction_id: int) -> EthernetFrame | None:
        if not self.interface.admin_up or not self.interface.link_up:
            return None
        discover = DhcpDiscover(transaction_id, self.mac)
        self._transaction = transaction_id
        self._offer = None
        return self._dhcp_frame(discover)

    def _dhcp_frame(self, message: DhcpDiscover | DhcpRequest) -> EthernetFrame:
        packet = L3Payload(_UNSPECIFIED, _BROADCAST_IP, 17, UdpDatagram(68, 67, message))
        return EthernetFrame(self.mac, _BROADCAST_MAC, 0x0800, packet)

    def _receive_dhcp(self, packet: L3Payload, udp: L4Payload) -> EthernetFrame | None:
        message = udp.data
        if (udp.source_port, udp.destination_port) != (67, 68):
            return None
        if not isinstance(message, (DhcpOffer, DhcpAck)):
            return None
        if message.transaction_id != self._transaction or message.client_mac != self.mac:
            return None
        if packet.destination_ip not in (_BROADCAST_IP, message.client_ip):
            return None
        if isinstance(message, DhcpOffer):
            if self._offer is None:
                self._offer = message
                request = DhcpRequest(message.transaction_id, self.mac, message.server_id, message.client_ip)
                return self._dhcp_frame(request)
        elif (
            self._offer is not None
            and message.server_id == self._offer.server_id
            and message.client_ip == self._offer.client_ip
        ):
            if self.address != message.client_ip:
                self.arp_cache.clear()
            self.address = message.client_ip
            self.lease = message
            self._transaction = None
            self._offer = None
        return None

    def receive(self, frame: EthernetFrame) -> EthernetFrame | None:
        if not self.interface.admin_up or not self.interface.link_up:
            return None
        if frame.ethertype == EAPOL_ETHERTYPE:
            return self._receive_eapol(frame)
        if frame.destination_mac not in (self.mac, _BROADCAST_MAC):
            return None
        ip = frame.payload
        if frame.ethertype == 0x0800 and isinstance(ip, L3Payload):
            if self.transit and frame.destination_mac == self.mac and ip.destination_ip not in (self.address, _BROADCAST_IP):
                return self.transit(frame)
            if self.iptables:
                verdict = self.iptables.evaluate(Chain.INPUT, ip)
                if verdict != Verdict.ACCEPT:
                    return rejection(frame, self.address) if verdict == Verdict.REJECT else None
        reply = self._local_reply(frame)
        if reply and self.iptables and self.iptables.inspect(Chain.OUTPUT, reply) != Verdict.ACCEPT:
            return None
        return reply

    def _local_reply(self, frame: EthernetFrame) -> EthernetFrame | None:
        packet = frame.payload
        if frame.ethertype == 0x0806 and isinstance(packet, (ArpRequest, ArpReply)):
            if packet.target_ip != self.address or packet.sender_mac != frame.source_mac:
                return None
            if isinstance(packet, ArpReply) and packet.target_mac != self.mac:
                return None
            if packet.sender_ip != _UNSPECIFIED:
                self.arp_cache[packet.sender_ip] = packet.sender_mac
            if isinstance(packet, ArpRequest):
                reply = ArpReply(packet.target_ip, self.mac, packet.sender_ip, packet.sender_mac)
                return EthernetFrame(self.mac, frame.source_mac, 0x0806, reply)
        if frame.ethertype == 0x0800 and isinstance(packet, L3Payload):
            if packet.protocol == 17 and isinstance(packet.payload, L4Payload):
                return self._receive_dhcp(packet, packet.payload)
            echo = packet.payload
            if (
                frame.destination_mac == self.mac
                and packet.destination_ip == self.address
                and packet.protocol == 1
                and isinstance(echo, IcmpEchoRequest)
            ):
                response = IcmpEchoReply(echo.identifier, echo.sequence, echo.data)
                ip = L3Payload(packet.destination_ip, packet.source_ip, 1, response)
                return EthernetFrame(self.mac, frame.source_mac, 0x0800, ip)
        return None
