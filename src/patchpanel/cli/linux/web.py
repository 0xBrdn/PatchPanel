from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from patchpanel.packets.http_tls import Certificate, HttpRequest, HttpResponse, TlsHandshakeSummary


@dataclass
class WebEndpoint:
    handle: Callable[[HttpRequest], HttpResponse]
    certificate: Certificate | None = None
    available: Callable[[], bool] = lambda: True

    def handshake(self, host: str) -> TlsHandshakeSummary:
        if self.certificate is None:
            raise ValueError("Endpoint does not support TLS")
        return TlsHandshakeSummary(host, "TLS 1.3", "TLS_AES_128_GCM_SHA256", self.certificate)

    def verify(self, host: str, trusted: set[Certificate]) -> None:
        cert = self.certificate
        if cert not in trusted or cert is None:
            raise ValueError("Untrusted certificate")
        names = cert.dns_names or (cert.subject.removeprefix("CN="),)
        if host.lower() not in {name.lower() for name in names}:
            raise ValueError("Certificate hostname mismatch")
        if not cert.not_before <= datetime.now(UTC) <= cert.not_after:
            raise ValueError("Certificate is outside its validity period")
