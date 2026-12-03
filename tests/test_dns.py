import pytest

from patchpanel.packets.dns import DnsQuery, DnsRecord, DnsResponse

pytestmark = pytest.mark.v1


def test_dns_response_matches_the_question_and_carries_answers() -> None:
    query = DnsQuery(42, "switch.example.")
    answer = DnsRecord(query.name, "A", "192.0.2.1", ttl=60)
    reply = DnsResponse(query.transaction_id, query.name, query.record_type, (answer,))

    assert reply.transaction_id == query.transaction_id
    assert reply.response_code == 0
    assert reply.answers == (answer,)


def test_dns_name_error_has_no_answers() -> None:
    assert DnsResponse(0, "missing.example.", response_code=3).answers == ()


@pytest.mark.parametrize("transaction_id", [-1, 65536])
def test_dns_transaction_id_limits(transaction_id: int) -> None:
    with pytest.raises(ValueError, match="transaction ID"):
        DnsQuery(transaction_id, "switch.example.")
