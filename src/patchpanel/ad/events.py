from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import IntEnum


class EventId(IntEnum):
    LOGON = 4624
    FAILED_LOGON = 4625
    SPECIAL_PRIVILEGES_ASSIGNED = 4672
    USER_ACCOUNT_CREATED = 4720
    LOCAL_GROUP_MEMBER_ADDED = 4732
    PRIVILEGED_GROUP_MEMBER_ADDED = 4728
    TGT_ISSUED = 4768
    SERVICE_TICKET_ISSUED = 4769
    KERBEROS_PREAUTH_FAILED = 4771
    CREDENTIALS_VALIDATED = 4776
    NETWORK_SHARE_ACCESSED = 5140


_DETECTION_TAGS = {
    EventId.LOGON: ("authentication",),
    EventId.FAILED_LOGON: ("authentication", "failure"),
    EventId.SPECIAL_PRIVILEGES_ASSIGNED: ("logon", "privilege"),
    EventId.USER_ACCOUNT_CREATED: ("account-management",),
    EventId.PRIVILEGED_GROUP_MEMBER_ADDED: ("group-membership", "privilege"),
    EventId.LOCAL_GROUP_MEMBER_ADDED: ("group-membership", "local-group"),
    EventId.TGT_ISSUED: ("kerberos", "tgt"),
    EventId.SERVICE_TICKET_ISSUED: ("kerberos", "service-ticket"),
    EventId.KERBEROS_PREAUTH_FAILED: ("kerberos", "failure"),
    EventId.CREDENTIALS_VALIDATED: ("ntlm", "credential-validation"),
    EventId.NETWORK_SHARE_ACCESSED: ("smb", "share-access"),
}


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
    share: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def detection_tags(self) -> tuple[str, ...]:
        return _DETECTION_TAGS[self.event_id]
