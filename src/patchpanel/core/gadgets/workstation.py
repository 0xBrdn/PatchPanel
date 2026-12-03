from dataclasses import dataclass, field
from enum import StrEnum
from math import ceil

from patchpanel.ad.policy import WorkstationPolicy
from patchpanel.core.clock import SimClock
from patchpanel.core.events import Event, EventBus
from patchpanel.core.gadgets.payload import PayloadSummary, parse_payload


class PayloadOutcome(StrEnum):
    COMPLETED = "completed"
    USB_BLOCKED = "usb_blocked"
    SCREEN_LOCKED = "screen_locked"


@dataclass(frozen=True)
class USBInserted(Event):
    workstation_id: str
    device_id: str
    port_id: str
    tick: int


@dataclass(frozen=True)
class PayloadTelemetry(Event):
    insertion: USBInserted
    tick: int
    outcome: PayloadOutcome
    instructions_processed: int
    text_characters: int


@dataclass
class Workstation:
    id: str
    policy: WorkstationPolicy = field(default_factory=WorkstationPolicy)
    screen_locked: bool = False
    input_characters: int = field(default=0, init=False)

    def simulate_payload(
        self, source: str, *, device_id: str, port_id: str, clock: SimClock, events: EventBus,
    ) -> None:
        """Simulate one USB input batch using its parsed timing and text volume."""
        payload = parse_payload(source)
        insertion = USBInserted(self.id, device_id, port_id, clock.tick)
        events.publish(insertion)

        def outcome() -> PayloadOutcome:
            if not self.policy.permits_port(port_id, usb=True):
                return PayloadOutcome.USB_BLOCKED
            if self.screen_locked:
                return PayloadOutcome.SCREEN_LOCKED
            return PayloadOutcome.COMPLETED

        def finish(result: PayloadOutcome) -> None:
            processed = payload if result == PayloadOutcome.COMPLETED else PayloadSummary(0, 0, 0)
            self.input_characters += processed.text_characters
            events.publish(PayloadTelemetry(insertion, clock.tick, result,
                                            processed.instructions, processed.text_characters))

        initial = outcome()
        if initial != PayloadOutcome.COMPLETED or not payload.delay_ms:
            finish(initial)
        else:
            delay = max(1, ceil(payload.delay_ms / (clock.tick_seconds * 1000)))
            clock.schedule(delay, lambda: finish(outcome()))
