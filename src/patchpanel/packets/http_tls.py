from dataclasses import dataclass
from datetime import datetime

HTTP_PORT = 80
HTTPS_PORT = 443

type HttpHeaders = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class HttpRequest:
    method: str
    target: str
    headers: HttpHeaders = ()
    body: bytes = b""
    encrypted: bool = False


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    headers: HttpHeaders = ()
    body: bytes = b""
    encrypted: bool = False

    def __post_init__(self) -> None:
        if not 100 <= self.status_code <= 599:
            raise ValueError("HTTP status code must be between 100 and 599")


@dataclass(frozen=True)
class Certificate:
    subject: str
    issuer: str
    not_before: datetime
    not_after: datetime
    dns_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.not_after < self.not_before:
            raise ValueError("Certificate validity ends before it begins")


@dataclass(frozen=True)
class TlsHandshakeSummary:
    server_name: str
    version: str
    cipher_suite: str
    certificate: Certificate | None = None


type WebMessage = HttpRequest | HttpResponse | TlsHandshakeSummary
