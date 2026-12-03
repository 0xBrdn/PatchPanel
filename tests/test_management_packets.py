import pytest

from patchpanel.packets.frame import UdpDatagram
from patchpanel.packets.snmp import SNMP_PORT, SNMP_TRAP_PORT, Oid, SnmpGet, SnmpResponse, SnmpTrap, VarBind
from patchpanel.packets.syslog import SYSLOG_PORT, SyslogMessage


def test_syslog_priority_and_udp_destination() -> None:
    message = SyslogMessage("switch", 16, 4, "Interface down")
    assert message.priority == 132
    assert UdpDatagram(49152, SYSLOG_PORT, message).destination_port == 514


def test_snmp_get_response_and_unsolicited_trap() -> None:
    oid = (1, 3, 6, 1, 2, 1, 2, 2, 1, 10, 1)
    request = SnmpGet("lab", 42, (oid,))
    reply = SnmpResponse(request.community, request.request_id, (VarBind(oid, 123),))
    trap = SnmpTrap("lab", 43, 150, (1, 3, 6, 1, 6, 3, 1, 1, 5, 3), (VarBind(oid, 123),))
    assert UdpDatagram(49152, SNMP_PORT, request).destination_port == 161
    assert UdpDatagram(SNMP_PORT, 49152, reply).data.bindings[0].oid == request.oids[0]
    assert UdpDatagram(49152, SNMP_TRAP_PORT, trap).destination_port == 162
    assert trap.uptime_ticks == 150


@pytest.mark.parametrize("oid", [(1,), (3, 1), (1, 40), (2, -1), (2, 2**32)])
def test_invalid_object_identifier(oid: Oid) -> None:
    with pytest.raises(ValueError, match="object identifier"):
        SnmpGet("lab", 1, (oid,))


def test_invalid_management_fields() -> None:
    with pytest.raises(ValueError, match="facility"):
        SyslogMessage("switch", 24, 0, "")
    with pytest.raises(ValueError, match="severity"):
        SyslogMessage("switch", 0, 8, "")
    with pytest.raises(ValueError, match="request ID"):
        SnmpGet("lab", 2**31, ())
    with pytest.raises(ValueError, match="error index"):
        SnmpResponse("lab", 1, (), error_index=1)
    with pytest.raises(ValueError, match="uptime"):
        SnmpTrap("lab", 1, -1, (1, 3))
