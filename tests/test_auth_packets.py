import pytest

from patchpanel.packets.frame import TcpSegment, UdpDatagram
from patchpanel.packets.kerberos import (
    KERBEROS_PORT, ApRequest, AsReply, AsRequest, KerberosTicket, TgsReply, TgsRequest,
)
from patchpanel.packets.ntlm import NtlmAuthenticate, NtlmChallenge, NtlmNegotiate


@pytest.mark.parametrize("transport", [TcpSegment, UdpDatagram])
def test_kerberos_ticket_exchange(transport: type[TcpSegment] | type[UdpDatagram]) -> None:
    realm = "LAB.TEST"
    request = AsRequest(realm, "alex", preauthenticated=True)
    granting_ticket = KerberosTicket(realm, "krbtgt/LAB.TEST", "AES256")
    reply = AsReply(request.client, granting_ticket)
    service_request = TgsRequest("HTTP/panel.lab.test", reply.ticket)
    service_ticket = KerberosTicket(realm, service_request.service, "AES256")
    service_reply = TgsReply(reply.client, service_ticket)

    for message in (request, service_request):
        assert transport(49152, KERBEROS_PORT, message).data == message
    for message in (reply, service_reply):
        assert transport(KERBEROS_PORT, 49152, message).data == message
    assert TcpSegment(49153, 443, ApRequest(service_reply.ticket)).data.ticket == service_ticket


def test_ntlm_exchange_over_tcp() -> None:
    negotiate = NtlmNegotiate(flags=1)
    challenge = NtlmChallenge("LAB", flags=1)
    authenticate = NtlmAuthenticate(challenge.target_name, "alex", "DESKTOP")
    assert TcpSegment(49152, 445, negotiate).data.flags == 1
    assert TcpSegment(445, 49152, challenge).data.target_name == "LAB"
    assert TcpSegment(49152, 445, authenticate).data.domain == "LAB"
