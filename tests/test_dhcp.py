from ipaddress import IPv4Address

import pytest

from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import L4Payload

pytestmark = pytest.mark.v1


def test_initial_lease_exchange_preserves_client_and_transaction() -> None:
    server = IPv4Address("192.0.2.1")
    address = IPv4Address("192.0.2.20")
    discover = DhcpDiscover(42, "02-AA-00-00-00-01")
    offer = DhcpOffer(42, discover.client_mac, server, address, 3600)
    request = DhcpRequest(42, discover.client_mac, offer.server_id, offer.client_ip)
    ack = DhcpAck(42, discover.client_mac, request.server_id, request.requested_ip, 3600)

    messages = [discover, offer, request, ack]
    assert [message.message_type for message in messages] == [1, 2, 3, 5]
    assert all(message.client_mac == "02:aa:00:00:00:01" for message in messages)
    assert all(message.transaction_id == 42 for message in messages)
    assert (ack.server_id, ack.client_ip, ack.lease_seconds) == (server, address, 3600)
    assert L4Payload(68, 67, discover).data is discover
    assert L4Payload(67, 68, ack).data is ack


@pytest.mark.parametrize("value", [-1, 2**32])
def test_invalid_transaction_id(value: int) -> None:
    with pytest.raises(ValueError, match="transaction ID"):
        DhcpDiscover(value, "02:00:00:00:00:01")


@pytest.mark.parametrize("value", [-1, 2**32])
def test_invalid_lease_time(value: int) -> None:
    with pytest.raises(ValueError, match="lease time"):
        DhcpOffer(0, "02:00:00:00:00:01", IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), value)
