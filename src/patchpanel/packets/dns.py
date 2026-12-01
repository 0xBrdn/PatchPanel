from dataclasses import dataclass


@dataclass(frozen=True)
class _DnsMessage:
    transaction_id: int
    name: str
    record_type: str = "A"

    def __post_init__(self) -> None:
        if not 0 <= self.transaction_id <= 65535:
            raise ValueError("DNS transaction ID must fit in 16 bits")


@dataclass(frozen=True)
class DnsQuery(_DnsMessage):
    pass


@dataclass(frozen=True)
class DnsRecord:
    name: str
    record_type: str
    value: str
    ttl: int

    def __post_init__(self) -> None:
        if not 0 <= self.ttl <= 0x7FFFFFFF:
            raise ValueError("DNS TTL must be between 0 and 2147483647")


@dataclass(frozen=True)
class DnsResponse(_DnsMessage):
    answers: tuple[DnsRecord, ...] = ()
    response_code: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.response_code <= 15:
            raise ValueError("DNS header response code must fit in 4 bits")
