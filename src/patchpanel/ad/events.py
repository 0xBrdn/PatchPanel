from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import IntEnum


class EventId(IntEnum):
    LOGON = 4624
    FAILED_LOGON = 4625
    PRIVILEGED_GROUP_MEMBER_ADDED = 4728
    TGT_ISSUED = 4768
    SERVICE_TICKET_ISSUED = 4769


@dataclass(frozen=True, kw_only=True)
class SecurityEvent:
    event_id: EventId
    domain: str
    account: str
    method: str | None = None
    reason: str | None = None
    group: str | None = None
    spn: str | None = None
    ticket_encryption: str | None = None
    preauth_required: bool | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
