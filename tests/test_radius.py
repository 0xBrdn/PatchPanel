from dataclasses import replace

import pytest

from patchpanel.packets.frame import UdpDatagram
from patchpanel.packets.radius import AccessAccept, AccessReject, AccessRequest

pytestmark = pytest.mark.v1


def test_request_authentication() -> None:
    request = AccessRequest.create(255, b"secret")
    assert UdpDatagram(49152, 1812, request).data is request
    assert request.code == 1
    assert request.validates(b"secret")
    assert not request.validates(b"incorrect")
    assert not replace(request, identifier=0).validates(b"secret")


@pytest.mark.parametrize(("model", "code"), [(AccessAccept, 2), (AccessReject, 3)])
def test_response_authentication(model, code: int) -> None:
    request = AccessRequest.create(0, b"secret")
    response = model.create(request, b"secret")
    assert response.code == code
    assert response.validates(request, b"secret")
    assert not response.validates(request, b"incorrect")
    assert not response.validates(AccessRequest.create(0, b"secret"), b"secret")
    assert not replace(response, authenticator=bytes(16)).validates(request, b"secret")
    assert not replace(response, message_authenticator=bytes(16)).validates(request, b"secret")


@pytest.mark.parametrize(("identifier", "secret"), [(-1, b"s"), (256, b"s"), (0, b"")])
def test_invalid_request(identifier: int, secret: bytes) -> None:
    with pytest.raises(ValueError):
        AccessRequest.create(identifier, secret)
