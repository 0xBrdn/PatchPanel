from enum import StrEnum
from math import isfinite
from pathlib import Path

import msgspec

from patchpanel.core.detection.radio import WitnessRadio
from patchpanel.core.detection.suspicion import SuspicionTier
from patchpanel.core.events import CameraDetected, EventBus
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.npc import NPC, Role


class ContextFlag(StrEnum):
    HAS_BADGE = "has_badge"
    IT_VEST = "it_vest"
    ESCORTED = "escorted"


class Modifier(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    factor: float
    observer: Role | None = None
    subject: Role | None = None
    context: ContextFlag | None = None

    def __post_init__(self) -> None:
        if not isfinite(self.factor) or self.factor < 0:
            raise ValueError("Observation factor must be finite and nonnegative")


class ObservationRule(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    points: float
    modifiers: tuple[Modifier, ...] = ()

    def __post_init__(self) -> None:
        if not isfinite(self.points) or self.points < 0:
            raise ValueError("Observation points must be finite and nonnegative")


class ObservationRules(msgspec.Struct, forbid_unknown_fields=True):
    rules: dict[str, ObservationRule]

    def monitor_camera(self, camera_id: str, witness: NPC, events: EventBus, *, radio: WitnessRadio | None = None) -> None:
        """Route new sightings from the assigned camera to its observer."""
        if "camera_sighting" not in self.rules:
            raise ValueError("Camera monitoring requires a camera_sighting observation rule")

        def on_sighting(event: CameraDetected) -> None:
            if event.camera_id == camera_id and event.actor_id != witness.id:
                self.observe(witness, "camera_sighting", radio=radio)

        events.subscribe(CameraDetected, on_sighting)

    def observe(
        self, witness: NPC, trigger: str, *, subject: Role | None = None,
        context: frozenset[ContextFlag] = frozenset(), radio: WitnessRadio | None = None,
    ) -> float:
        """Apply a witnessed trigger and return the change in this NPC's suspicion."""
        rule = self.rules[trigger]
        points = rule.points
        for modifier in rule.modifiers:
            if modifier.observer is not None and modifier.observer != witness.role:
                continue
            if modifier.subject is not None and modifier.subject != subject:
                continue
            if modifier.context is None or modifier.context in context:
                points *= modifier.factor
        before = witness.suspicion.score
        previous_tier = witness.suspicion.tier
        witness.suspicion.accumulate(points)
        if radio is not None and previous_tier != SuspicionTier.ALERTED and witness.suspicion.tier == SuspicionTier.ALERTED:
            radio.report(witness, trigger)
        return witness.suspicion.score - before


def load_observation_rules(path: Path) -> ObservationRules:
    data = load_yaml(path)
    try:
        return msgspec.convert(data, ObservationRules)
    except ValueError as error:
        raise SchemaError(f"{path}: {error}") from error
