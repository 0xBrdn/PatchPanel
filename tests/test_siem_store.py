from ipaddress import IPv4Address

import pytest

from patchpanel.ad.events import EventId, SecurityEvent
from patchpanel.core.detection.tool_noise import NoiseProfile, ToolObserved
from patchpanel.core.events import BadgeScanned, CameraHeartbeatLost, EventBus
from patchpanel.network.firewall import FirewallAlert
from patchpanel.packets.syslog import SyslogMessage
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.store import EventStore


def test_collectors_share_a_time_index_and_query_fields() -> None:
    store = EventStore()
    bus = EventBus()
    times = iter([4, 2, 2, 5, 6, 7])
    collectors = Collectors(store, lambda: next(times), events=bus)
    collectors.collect(SyslogMessage("edge", 1, 4, "Link down"))
    collectors.collect(SecurityEvent(event_id=EventId.FAILED_LOGON, domain="lab", account="alice"))
    collectors.collect(FirewallAlert(1, "wan", "lan", None, None, IPv4Address(1), IPv4Address(2),
                                     6, 1234, 443, "Denied"), host="gateway")
    bus.publish(CameraHeartbeatLost("cam", "hall", (0, 0), 1))
    bus.publish(BadgeScanned("door", None, None, "hall", 2, False, "Unknown badge"))
    bus.publish(ToolObserved("desk", "example", NoiseProfile(1, 2, 3)))
    assert [r.source for r in store.query()] == ["ad", "firewall", "syslog", "camera", "badge", "edr"]
    assert [r.host for r in store.query('(event_id == 4625 or destination_port == 443) and not host == "edge"',
                                        start=2, end=4)] == ["lab", "gateway"]
    assert [r.host for r in store.query("granted == False or edr >= 3")] == ["door", "desk"]
    with pytest.raises(ValueError):
        store.query("unknown()")
