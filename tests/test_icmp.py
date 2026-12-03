from ipaddress import IPv4Address

import pytest

from patchpanel.packets.frame import L3Payload
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(("model", "icmp_type"), [(IcmpEchoRequest, 8), (IcmpEchoReply, 0)])
def test_ipv4_carries_echo_messages(
    model: type[IcmpEchoRequest | IcmpEchoReply], icmp_type: int
) -> None:
    echo = model(0, 65535, b"ping")
    packet = L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 1, echo)
    assert packet.payload is echo
    assert (echo.type, echo.code) == (icmp_type, 0)
    assert (echo.identifier, echo.sequence, echo.data) == (0, 65535, b"ping")


@pytest.mark.parametrize(("identifier", "sequence"), [(-1, 0), (65536, 0), (0, -1), (0, 65536)])
def test_echo_fields_must_fit_in_sixteen_bits(identifier: int, sequence: int) -> None:
    with pytest.raises(ValueError, match="identifier and sequence"):
        IcmpEchoRequest(identifier, sequence)
