from dataclasses import dataclass

KERBEROS_PORT = 88


@dataclass(frozen=True)
class KerberosTicket:
    realm: str
    service: str
    encryption_type: str


@dataclass(frozen=True)
class AsRequest:
    realm: str
    client: str
    preauthenticated: bool


@dataclass(frozen=True)
class AsReply:
    client: str
    ticket: KerberosTicket


@dataclass(frozen=True)
class TgsRequest:
    service: str
    granting_ticket: KerberosTicket


@dataclass(frozen=True)
class TgsReply:
    client: str
    ticket: KerberosTicket


@dataclass(frozen=True)
class ApRequest:
    ticket: KerberosTicket
    mutual_authentication: bool = False


type KerberosMessage = AsRequest | AsReply | TgsRequest | TgsReply | ApRequest
