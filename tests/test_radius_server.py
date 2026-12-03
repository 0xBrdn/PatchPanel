from dataclasses import replace

import pytest

from patchpanel.network.radius import RadiusServer, certificate_request, mab_request, password_request
from patchpanel.packets.radius import AccessAccept, AccessReject, AccessRequest

pytestmark = pytest.mark.v1


SECRET = b"switch secret"
MAC = "aa:bb:cc:dd:ee:ff"


@pytest.fixture
def server() -> RadiusServer:
    return RadiusServer(
        SECRET, users={"alice": "password"}, client_certificates=[b"client cert"], mac_whitelist=[MAC]
    )


@pytest.mark.parametrize(
    ("request_packet", "reply_type"),
    [
        (password_request(1, SECRET, "alice", "password"), AccessAccept),
        (password_request(2, SECRET, "alice", "wrong"), AccessReject),
        (password_request(3, SECRET, "bob", "password"), AccessReject),
        (certificate_request(4, SECRET, b"client cert"), AccessAccept),
        (certificate_request(5, SECRET, b"unknown cert"), AccessReject),
        (mab_request(6, SECRET, "AA-BB-CC-DD-EE-FF"), AccessAccept),
        (mab_request(7, SECRET, "00:11:22:33:44:55"), AccessReject),
        (AccessRequest.create(8, SECRET), AccessReject),
        (AccessRequest.create(9, SECRET, bytes((31, 0))), AccessReject),
    ],
)
def test_authentication(server, request_packet, reply_type):
    reply = server.authenticate(request_packet)
    assert isinstance(reply, reply_type)
    assert reply.validates(request_packet, SECRET)


def test_untrusted_requests_are_discarded(server: RadiusServer) -> None:
    assert server.authenticate(mab_request(1, b"wrong secret", MAC)) is None
    valid = mab_request(1, SECRET, MAC)
    unknown = certificate_request(1, SECRET, b"unknown")
    assert server.authenticate(replace(unknown, attributes=valid.attributes)) is None


def test_mixed_methods_are_rejected(server: RadiusServer) -> None:
    bad_password = password_request(1, SECRET, "alice", "wrong")
    mac = mab_request(1, SECRET, MAC)
    mixed = AccessRequest.create(1, SECRET, bad_password.attributes + mac.attributes)
    assert isinstance(server.authenticate(mixed), AccessReject)
