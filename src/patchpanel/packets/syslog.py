from dataclasses import dataclass

SYSLOG_PORT = 514


@dataclass(frozen=True)
class SyslogMessage:
    hostname: str
    facility: int
    severity: int
    message: str

    def __post_init__(self) -> None:
        if type(self.facility) is not int or not 0 <= self.facility <= 23:
            raise ValueError("Syslog facility must be between 0 and 23")
        if type(self.severity) is not int or not 0 <= self.severity <= 7:
            raise ValueError("Syslog severity must be between 0 and 7")

    @property
    def priority(self) -> int:
        return 8 * self.facility + self.severity
