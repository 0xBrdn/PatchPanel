from dataclasses import fields
from typing import Final

from patchpanel.packets import bgp, kerberos, ntlm, snmp
from patchpanel.packets.frame import EthernetFrame, L2Payload, L3Payload, L4Payload
from patchpanel.packets.http_tls import HttpRequest, HttpResponse, TlsHandshakeSummary
from patchpanel.packets.ipsec import EspSummary, IsakmpSummary
from patchpanel.packets.lacp import LacpPdu
from patchpanel.packets.name_resolution import NameQuery, NameResponse
from patchpanel.packets.remote_access import AuthResult, SessionBanner, SessionData
from patchpanel.packets.syslog import SyslogMessage


_MESSAGES: Final = {
    SyslogMessage: ("syslog", "Message"),
    snmp.SnmpGet: ("snmp", "GET"), snmp.SnmpResponse: ("snmp", "RESPONSE"), snmp.SnmpTrap: ("snmp", "TRAP"),
    TlsHandshakeSummary: ("tls", "Handshake"),
    kerberos.AsRequest: ("kerberos", "AS-REQ"), kerberos.AsReply: ("kerberos", "AS-REP"),
    kerberos.TgsRequest: ("kerberos", "TGS-REQ"), kerberos.TgsReply: ("kerberos", "TGS-REP"),
    kerberos.ApRequest: ("kerberos", "AP-REQ"),
    ntlm.NtlmNegotiate: ("ntlm", "NEGOTIATE"), ntlm.NtlmChallenge: ("ntlm", "CHALLENGE"),
    ntlm.NtlmAuthenticate: ("ntlm", "AUTHENTICATE"),
    bgp.BgpOpen: ("bgp", "OPEN"), bgp.BgpUpdate: ("bgp", "UPDATE"),
    bgp.BgpKeepalive: ("bgp", "KEEPALIVE"), bgp.BgpNotification: ("bgp", "NOTIFICATION"),
    LacpPdu: ("lacp", "PDU"), IsakmpSummary: ("isakmp", "Exchange"), EspSummary: ("esp", "Packet"),
}

PROTOCOL_NAMES = {proto for proto, _ in _MESSAGES.values()} | {
    "telnet", "ssh", "http", "https", "llmnr", "nbt-ns", "mdns",
}


def packet_message(frame: EthernetFrame) -> object:
    payload = frame.payload
    if isinstance(payload, L3Payload):
        payload = payload.payload
    if isinstance(payload, (L2Payload, L4Payload)):
        return payload.data
    return payload


def message_kind(message: object) -> tuple[str, str]:
    if isinstance(message, (SessionBanner, SessionData, AuthResult)):
        return message.protocol.value, type(message).__name__
    if isinstance(message, (HttpRequest, HttpResponse)):
        return ("https" if message.encrypted else "http"), ("Request" if isinstance(message, HttpRequest) else "Response")
    if isinstance(message, (NameQuery, NameResponse)):
        return message.service.name.lower().replace("_", "-"), ("Query" if isinstance(message, NameQuery) else "Response")
    return _MESSAGES.get(type(message), ("", ""))


def message_summary(message: object) -> str:
    protocol, kind = message_kind(message)
    if not protocol:
        return ""
    label = f"{protocol.upper()} {kind}"
    if isinstance(message, (SessionData, AuthResult, HttpRequest, HttpResponse)) and message.encrypted:
        return f"{protocol.upper()} encrypted payload"
    details = " ".join(f"{field.name}={getattr(message, field.name)}" for field in fields(message) if field.repr)
    marker = ""
    if isinstance(message, HttpRequest) and any(
        name.lower() in ("authorization", "proxy-authorization") and value.lower().split()[:1] == ["basic"] for name, value in message.headers
    ):
        marker = " [cleartext credential: HTTP Basic]"
    elif isinstance(message, SessionData) and any(
        label in message.payload.lower() for label in (b"password=", b"password:", b"pass ")
    ):
        marker = " [cleartext credential: Telnet]"
    elif isinstance(message, ntlm.NtlmAuthenticate) and message.response_version == 2:
        marker = " [NetNTLMv2 challenge-response]"
    return f"{label}{marker} {details}".rstrip()
