from patchpanel.core.events import EventBus, LinkStateChanged, PortRef
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.siem.correlation import Severity
from patchpanel.siem.triage import IncidentSeverityChanged
from patchpanel.ui.render.device_leds import DeviceLeds, LedState


def test_port_activity_is_sampled_and_expires_between_samples() -> None:
    events = EventBus()
    device = PhysicalDevice("sw", "switch", "office", "rack", [NetworkInterface("p1", 100, link_up=True)])
    leds = DeviceLeds([device], events)
    port = PortRef("sw", "p1")
    assert leds.rack_ports["rack"] == [port]
    reads: list[PortRef] = []

    def counter(ref: PortRef) -> int:
        reads.append(ref)
        return len(reads)

    leds.sample(0, counter)
    leds.sample(0.1, counter)
    assert reads == [port]
    assert leds.state(port, 0.1) == LedState.LINK
    leds.sample(0.2, counter)
    assert leds.state(port, 0.2) == LedState.ACTIVITY
    assert leds.state(port, 0.31) == LedState.LINK
    events.publish(LinkStateChanged(port, False))
    assert leds.state(port, 0.31) == LedState.OFF
    events.publish(LinkStateChanged(port, True))
    assert leds.state(port, 0.31) == LedState.LINK


def test_alert_blinks_until_the_last_high_incident_is_downgraded() -> None:
    events = EventBus()
    leds = DeviceLeds([], events)
    for start in (1.0, 2.0):
        events.publish(IncidentSeverityChanged("host", start, None, Severity.HIGH))
    events.publish(IncidentSeverityChanged("host", 1.0, Severity.HIGH, Severity.MEDIUM))
    assert leds.alert_lit(2)
    assert not leds.alert_lit(2.5)
    events.publish(IncidentSeverityChanged("host", 2.0, Severity.HIGH, Severity.MEDIUM))
    assert not leds.alert_lit(3)
