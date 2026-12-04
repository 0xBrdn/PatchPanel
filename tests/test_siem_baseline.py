from patchpanel.ad.events import EventId, SecurityEvent
from patchpanel.core.events import BadgeScanned, CameraHeartbeatLost, EventBus
from patchpanel.core.gadgets.workstation import USBInserted
from patchpanel.packets.syslog import SyslogMessage
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.rules import RuleEngine
from patchpanel.siem.store import EventStore


def test_baseline_matches_collected_telemetry() -> None:
    store = EventStore()
    bus = EventBus()
    collector = Collectors(store, lambda: 10, events=bus)
    for message in ("Port security violation on Gi1", "DHCP snooping drop on Gi1", "ARP inspection drop on Gi1: invalid"):
        collector.collect(SyslogMessage("edge", 23, 4, message))
    for _ in range(5):
        collector.collect(SecurityEvent(event_id=EventId.FAILED_LOGON, domain="lab", account="user"))
    for _ in range(3):
        collector.collect(SecurityEvent(event_id=EventId.SERVICE_TICKET_ISSUED, domain="lab", account="user",
                                        ticket_encryption="RC4"))
    collector.collect(SecurityEvent(event_id=EventId.TGT_ISSUED, domain="lab", account="user", preauth_required=False))
    collector.collect(SecurityEvent(event_id=EventId.SPECIAL_PRIVILEGES_ASSIGNED, domain="lab", account="user",
                                    method="NTLM"))
    bus.publish(USBInserted("desk", "device", "usb0", 10))
    bus.publish(CameraHeartbeatLost("cam", "hall", (0, 0), 9))
    bus.publish(BadgeScanned("door", "copy", "original", "hall", 10, False, "Anti-passback"))
    bus.publish(BadgeScanned("door", "original", "original", "hall", 10, True, "Access granted"))
    assert [alert.rule_id for alert in RuleEngine.baseline().evaluate(store)] == [
        "port-security-violation", "dhcp-snooping-drop", "arp-inspection-drop", "failed-logon-burst",
        "rc4-service-ticket-burst", "tgt-without-required-preauth", "privileged-ntlm-logon",
        "usb-insertion", "camera-offline", "badge-denied", "badge-credential-mismatch",
    ]
