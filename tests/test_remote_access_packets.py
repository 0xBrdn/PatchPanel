import pytest

from patchpanel.packets.frame import TcpFlag, TcpSegment
from patchpanel.packets.remote_access import SSH_PORT, TELNET_PORT, AuthResult, RemoteProtocol, SessionBanner, SessionData


@pytest.mark.parametrize(("protocol", "port", "greeting", "encrypted"), [
    (RemoteProtocol.TELNET, TELNET_PORT, "Lab console", False),
    (RemoteProtocol.SSH, SSH_PORT, "SSH-2.0-PatchPanel", True),
])
def test_session_phases_over_tcp(protocol: RemoteProtocol, port: int, greeting: str, encrypted: bool) -> None:
    banner = SessionBanner(protocol, greeting)
    segment = TcpSegment(port, 49152, banner, flags=TcpFlag.ACK)
    assert segment.data == banner
    assert segment.data.text == greeting
    assert not segment.data.encrypted
    for accepted in (False, True):
        result = AuthResult(protocol, accepted)
        assert TcpSegment(port, 49152, result).data.accepted is accepted
        assert result.encrypted is encrypted
    data = SessionData(protocol, b"session bytes")
    assert TcpSegment(49152, port, data).data.payload == b"session bytes"
    assert data.encrypted is encrypted
