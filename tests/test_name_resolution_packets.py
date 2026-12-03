import pytest

from patchpanel.packets.dns import DnsRecord
from patchpanel.packets.frame import UdpDatagram
from patchpanel.packets.name_resolution import NameQuery, NameResponse, NameService


@pytest.mark.parametrize(("service", "port", "identifier", "name", "kind"), [
    (NameService.LLMNR, 5355, 65535, "printer", "A"),
    (NameService.NBT_NS, 137, 42, "PRINTER<20>", "NB"),
    (NameService.MDNS, 5353, 0, "printer.local", "A"),
])
def test_local_name_exchange(service: NameService, port: int, identifier: int, name: str, kind: str) -> None:
    query = NameQuery(service, identifier, name, kind)
    record = DnsRecord(name, kind, "192.0.2.10", 120)
    response = NameResponse(service, identifier, name, kind, (record,))
    client_port = port if service == NameService.MDNS else 49152
    assert UdpDatagram(client_port, service, query).destination_port == port
    assert UdpDatagram(service, client_port, response).data.answers == (record,)
    assert response.transaction_id == query.transaction_id


@pytest.mark.parametrize("identifier", [-1, 65536])
def test_invalid_transaction_id(identifier: int) -> None:
    with pytest.raises(ValueError, match="transaction ID"):
        NameQuery(NameService.LLMNR, identifier, "printer", "A")


def test_negative_name_response() -> None:
    response = NameResponse(NameService.NBT_NS, 17, "PRINTER<20>", "NB", response_code=3)
    assert response.answers == ()
    with pytest.raises(ValueError, match="response code"):
        NameResponse(NameService.NBT_NS, 17, "PRINTER<20>", "NB", response_code=16)
