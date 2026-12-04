from patchpanel.siem.correlation import Severity, correlate
from patchpanel.siem.rules import RuleEngine
from patchpanel.siem.store import EventStore, Record


def test_baseline_detections_form_scoped_chronological_incidents() -> None:
    store = EventStore()
    for record in (
        Record(70, "edr", "desk", "usb_inserted", {}),
        Record(5, "camera", "cam", "heartbeat_lost", {"room_id": "lab"}),
        Record(20, "syslog", "switch", "message", {"code": "arp_inspection_drop"}),
        Record(10, "badge", "door", "scan", {"from_room": "lab", "granted": False}),
        Record(21, "edr", "other", "usb_inserted", {}),
        Record(30, "edr", "desk", "usb_inserted", {}),
        Record(75, "camera", "cam", "heartbeat_lost", {"room_id": "lab"}),
    ):
        store.add(record)
    detections = RuleEngine.baseline().evaluate(store)
    assert correlate(detections) == []
    rooms = {"door": "lab", "cam": "lab", "switch": "lab", "desk": "lab"}
    first, second = correlate(reversed(detections), max_gap_seconds=10,
                              entity_for=lambda record: rooms.get(record.host, record.host))
    assert first.entity == second.entity == "lab"
    assert first.severity == Severity.HIGH and second.severity == Severity.MEDIUM
    assert [d.trigger.timestamp for d in first.timeline] == [5, 10, 20, 30]
    assert first.tags == {"defense-evasion", "initial-access", "credential-access"}
    assert [d.trigger.timestamp for d in second.timeline] == [70, 75]
