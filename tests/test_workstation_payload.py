import pytest

from patchpanel.ad import Domain, WorkstationPolicy
from patchpanel.core.clock import SimClock
from patchpanel.core.events import Event, EventBus
from patchpanel.core.gadgets.payload import PayloadSyntaxError
from patchpanel.core.gadgets.workstation import PayloadOutcome, PayloadTelemetry, USBInserted, Workstation


def test_simulated_input_and_endpoint_telemetry_follow_the_clock() -> None:
    station = Workstation("office")
    clock, events = SimClock(0.1), EventBus()
    seen: list[Event] = []
    events.subscribe(seen.append)
    station.simulate_payload("DELAY 101\nSTRING hello\nENTER", device_id="stick", port_id="usb1",
                             clock=clock, events=events)
    insertion = USBInserted("office", "stick", "usb1", 0)
    clock.advance()
    assert seen == [insertion]
    assert station.input_characters == 0
    clock.advance()
    assert station.input_characters == 5
    assert seen == [insertion, PayloadTelemetry(insertion, 2, PayloadOutcome.COMPLETED, 3, 5)]


@pytest.mark.parametrize(("policy", "locked", "expected"), [
    (WorkstationPolicy(usb_enabled=False), True, PayloadOutcome.USB_BLOCKED),
    (WorkstationPolicy(blocked_ports={"USB1"}), False, PayloadOutcome.USB_BLOCKED),
    (WorkstationPolicy(), True, PayloadOutcome.SCREEN_LOCKED),
])
def test_denial_logs_insertion_without_processing_input(
    policy: WorkstationPolicy, locked: bool, expected: PayloadOutcome,
) -> None:
    domain = Domain("lab")
    office = domain.add_ou("Office")
    domain.set_workstation_policy(None, policy)
    station = Workstation("office", domain.workstation_policy(office), locked)
    clock, events = SimClock(), EventBus()
    seen: list[Event] = []
    events.subscribe(seen.append)
    station.simulate_payload("DELAY 100\nSTRING hello", device_id="stick", port_id="usb1", clock=clock, events=events)
    insertion = USBInserted("office", "stick", "usb1", 0)
    assert seen == [insertion, PayloadTelemetry(insertion, 0, expected, 0, 0)]
    assert station.input_characters == 0


def test_lock_during_delay_and_malformed_input() -> None:
    station = Workstation("office")
    clock, events = SimClock(1), EventBus()
    reports: list[PayloadTelemetry] = []
    events.subscribe(PayloadTelemetry, reports.append)
    station.simulate_payload("DELAY 1000\nSTRING hello", device_id="stick", port_id="usb1", clock=clock, events=events)
    station.screen_locked = True
    clock.advance()
    assert reports[0].outcome == PayloadOutcome.SCREEN_LOCKED
    assert station.input_characters == 0
    with pytest.raises(PayloadSyntaxError):
        station.simulate_payload("DELAY invalid", device_id="stick", port_id="usb1", clock=clock, events=events)
    assert len(reports) == 1
