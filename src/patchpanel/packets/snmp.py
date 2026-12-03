from dataclasses import dataclass, field

SNMP_PORT = 161
SNMP_TRAP_PORT = 162

type Oid = tuple[int, ...]


def _validate_oid(oid: Oid) -> None:
    if (not 2 <= len(oid) <= 128 or any(type(n) is not int or not 0 <= n <= 0xFFFFFFFF for n in oid)
            or oid[0] > 2 or (oid[0] < 2 and oid[1] > 39)):
        raise ValueError(f"Invalid SNMP object identifier: {oid}")


@dataclass(frozen=True)
class VarBind:
    oid: Oid
    value: int | str | bytes | Oid | None

    def __post_init__(self) -> None:
        _validate_oid(self.oid)
        if isinstance(self.value, tuple):
            _validate_oid(self.value)


@dataclass(frozen=True)
class _SnmpMessage:
    community: str = field(repr=False)
    request_id: int

    def __post_init__(self) -> None:
        if type(self.request_id) is not int or not -(2**31) <= self.request_id < 2**31:
            raise ValueError("SNMP request ID must fit in a signed 32-bit integer")


@dataclass(frozen=True)
class SnmpGet(_SnmpMessage):
    oids: tuple[Oid, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        for oid in self.oids:
            _validate_oid(oid)


@dataclass(frozen=True)
class SnmpResponse(_SnmpMessage):
    bindings: tuple[VarBind, ...]
    error_status: int = 0
    error_index: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.error_status <= 18:
            raise ValueError("Invalid SNMP response error status")
        if not 0 <= self.error_index <= len(self.bindings) or (self.error_status == 0 and self.error_index != 0):
            raise ValueError("Invalid SNMP response error index")


@dataclass(frozen=True)
class SnmpTrap(_SnmpMessage):
    uptime_ticks: int
    trap_oid: Oid
    bindings: tuple[VarBind, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        _validate_oid(self.trap_oid)
        if type(self.uptime_ticks) is not int or not 0 <= self.uptime_ticks <= 0xFFFFFFFF:
            raise ValueError("SNMP uptime must fit in an unsigned 32-bit TimeTicks value")


type SnmpMessage = SnmpGet | SnmpResponse | SnmpTrap
