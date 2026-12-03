from patchpanel.core.clock import SimClock
from patchpanel.core.detection.observations import ObservationRule, ObservationRules
from patchpanel.core.detection.radio import WitnessRadio
from patchpanel.core.events import AlertRaised, EventBus
from patchpanel.core.npc import NPC, Role


def test_newly_alerted_witness_reports_the_observation_after_delay() -> None:
    clock, events = SimClock(), EventBus()
    radio = WitnessRadio(clock, events, delay_ticks=2)
    alerts: list[AlertRaised] = []
    events.subscribe(AlertRaised, alerts.append)
    witness = NPC("lee", "lab", (4, 2), role=Role.EMPLOYEE)
    rules = ObservationRules({"noise": ObservationRule(40)})
    rules.observe(witness, "noise", radio=radio)
    assert not radio.report(witness, "noise")
    clock.advance()
    rules.observe(witness, "noise", radio=radio)
    witness.room_id, witness.position = "hall", (1, 0)
    rules.observe(witness, "noise", radio=radio)
    clock.advance()
    assert alerts == []
    clock.advance()
    rules.observe(witness, "noise", radio=radio)
    clock.advance()
    clock.advance()
    assert alerts == [AlertRaised("lee", "noise", "lab", (4, 2), 1)]


def test_silencing_cancels_only_that_witness_and_preserves_new_deadlines() -> None:
    clock, events = SimClock(), EventBus()
    radio = WitnessRadio(clock, events, delay_ticks=2)
    alerts: list[AlertRaised] = []
    events.subscribe(AlertRaised, alerts.append)
    lee, kim = (NPC(name, "lab", (0, 0), role=Role.CLEANER) for name in ("lee", "kim"))
    for npc in (lee, kim):
        npc.suspicion.accumulate(80)
        assert radio.report(npc, "noise")
    clock.advance()
    radio.set_silenced("lee", True)
    assert not radio.report(lee, "noise")
    radio.set_silenced("lee", False)
    assert radio.report(lee, "noise")
    clock.advance()
    assert [alert.witness_id for alert in alerts] == ["kim"]
    clock.advance()
    assert [(alert.witness_id, alert.observed_tick) for alert in alerts] == [("kim", 0), ("lee", 1)]
