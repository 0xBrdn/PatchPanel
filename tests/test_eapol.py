import pytest

from patchpanel.packets.eapol import (
    EAPOL_ETHERTYPE,
    EapFailure,
    EapolPayload,
    EapolStart,
    EapRequestIdentity,
    EapResponse,
    EapSuccess,
)
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(
    ("payload", "packet_type", "code"),
    [
        (EapolStart(), 1, None),
        (EapRequestIdentity(0), 0, 1),
        (EapResponse(0, data=b"alice"), 0, 2),
        (EapSuccess(255), 0, 3),
        (EapFailure(255), 0, 4),
    ],
)
def test_ethernet_carries_eapol(payload: EapolPayload, packet_type: int, code: int | None) -> None:
    frame = EthernetFrame("02:00:00:00:00:01", "01:80:c2:00:00:03", EAPOL_ETHERTYPE, payload)
    assert frame.payload is payload
    assert frame.ethertype == 0x888E
    assert payload.packet_type == packet_type
    assert getattr(payload, "code", None) == code
    assert PacketFilter(protocol="eapol").matches(frame)


def test_identity_response_matches_request() -> None:
    request = EapRequestIdentity(42)
    response = EapResponse(request.identifier, data=b"alice")
    assert response.eap_type == request.eap_type == 1
    assert response.data == b"alice"


@pytest.mark.parametrize("identifier", [-1, 256])
def test_invalid_identifier(identifier: int) -> None:
    with pytest.raises(ValueError, match="identifier"):
        EapResponse(identifier)


@pytest.mark.parametrize("eap_type", [0, 256])
def test_invalid_response_type(eap_type: int) -> None:
    with pytest.raises(ValueError, match="response type"):
        EapResponse(1, eap_type)
