from datetime import UTC, datetime, timedelta

import pytest

from patchpanel.packets.frame import TcpSegment
from patchpanel.packets.http_tls import HTTP_PORT, HTTPS_PORT, Certificate, HttpRequest, HttpResponse, TlsHandshakeSummary


@pytest.mark.parametrize(("port", "encrypted"), [(HTTP_PORT, False), (HTTPS_PORT, True)])
def test_http_exchange_over_tcp(port: int, encrypted: bool) -> None:
    request = HttpRequest("GET", "/status", (("Host", "panel.test"),), encrypted=encrypted)
    headers = (("Set-Cookie", "first=1"), ("Set-Cookie", "second=2"))
    response = HttpResponse(200, headers, b"ready", encrypted=encrypted)
    assert TcpSegment(49152, port, request).data == request
    assert TcpSegment(port, 49152, response).data == response
    assert response.headers == headers
    assert request.encrypted is response.encrypted is encrypted


@pytest.mark.parametrize("status", [99, 600])
def test_invalid_status_code(status: int) -> None:
    with pytest.raises(ValueError, match="status code"):
        HttpResponse(status)


def test_handshake_carries_server_certificate() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    cert = Certificate("panel.test", "Lab CA", start, start + timedelta(days=30), ("panel.test",))
    handshake = TlsHandshakeSummary("panel.test", "TLS 1.3", "TLS_AES_128_GCM_SHA256", cert)
    assert TcpSegment(HTTPS_PORT, 49152, handshake).data.certificate == cert


def test_reversed_certificate_validity() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="validity"):
        Certificate("panel.test", "Lab CA", start, start - timedelta(seconds=1))
