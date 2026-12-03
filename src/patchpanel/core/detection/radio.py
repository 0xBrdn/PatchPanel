from patchpanel.core.clock import SimClock
from patchpanel.core.detection.suspicion import SuspicionTier
from patchpanel.core.events import AlertRaised, EventBus
from patchpanel.core.npc import NPC


class WitnessRadio:
    def __init__(self, clock: SimClock, events: EventBus, *, delay_ticks: int) -> None:
        if type(delay_ticks) is not int or delay_ticks < 1:
            raise ValueError("Radio delay must be a positive number of ticks")
        self._clock = clock
        self._events = events
        self._delay_ticks = delay_ticks
        self._pending: dict[str, AlertRaised] = {}
        self._silenced: set[str] = set()

    def report(self, witness: NPC, trigger: str) -> bool:
        witness_id = witness.id
        if witness.suspicion.tier != SuspicionTier.ALERTED or witness_id in self._silenced or witness_id in self._pending:
            return False
        alert = AlertRaised(witness_id, trigger, witness.room_id, witness.position, self._clock.tick)
        self._pending[witness_id] = alert

        def transmit() -> None:
            if self._pending.get(witness_id) is alert:
                del self._pending[witness_id]
                self._events.publish(alert)

        self._clock.schedule(self._delay_ticks, transmit)
        return True

    def set_silenced(self, witness_id: str, silenced: bool) -> None:
        if silenced:
            self._silenced.add(witness_id)
            self._pending.pop(witness_id, None)
        else:
            self._silenced.discard(witness_id)
