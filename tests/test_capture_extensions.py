from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.events import PortRef
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.display import compile_filter, frame_summary
from patchpanel.packets.frame import EthernetFrame, L3Payload, TcpSegment
from patchpanel.packets.http_tls import HttpRequest
from patchpanel.packets.ntlm import NtlmAuthenticate
from patchpanel.packets.remote_access import RemoteProtocol, SessionData


def web_frame(request: HttpRequest) -> EthernetFrame:
    transport = TcpSegment(49152, 443 if request.encrypted else 80, request)
    ip = L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 6, transport)
    return EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, ip)


def test_encrypted_http_hides_application_fields() -> None:
    request = HttpRequest("GET", "/Test Page", (("Authorization", "Basic example"),))
    clear = web_frame(request)
    encrypted = web_frame(replace(request, encrypted=True))
    assert compile_filter('http dst port 80 contains "Test Page"')(clear)
    assert "cleartext credential: HTTP Basic" in frame_summary(clear)
    assert compile_filter("https and port 443")(encrypted)
    assert not compile_filter('contains "Test Page"')(encrypted)
    assert "Basic" not in frame_summary(encrypted)


def test_nat_views_filter_the_observed_endpoints() -> None:
    capture = CaptureBuffer(4)
    port = PortRef("gateway", "wan")
    capture.attach(port)
    before = web_frame(HttpRequest("GET", "/"))
    after = replace(before, payload=replace(before.payload, source_ip=IPv4Address("198.51.100.1")))
    capture.record(port, before, nat_view="pre")
    capture.record(port, after, nat_view="post")
    pre, post = capture.snapshot()
    assert compile_filter("nat pre and src host 192.0.2.1")(pre)
    assert not compile_filter("nat pre")(post)
    assert capture.snapshot(nat_view="post") == (post,)
    assert "NAT post IP 198.51.100.1" in frame_summary(post)
    with pytest.raises(ValueError, match="nat post"):
        compile_filter("nat unknown")


def test_session_credential_markers() -> None:
    frame = web_frame(HttpRequest("GET", "/"))
    for message, marker in (
        (SessionData(RemoteProtocol.TELNET, b"password=example"), "cleartext credential: Telnet"),
        (NtlmAuthenticate("LAB", "alex", "DESKTOP", response_version=2), "NetNTLMv2 challenge-response"),
    ):
        packet = replace(frame, payload=replace(frame.payload, payload=TcpSegment(49152, 1234, message)))
        assert marker in frame_summary(packet)
