from dataclasses import dataclass, field
from enum import StrEnum

from patchpanel.core.actor import Actor
from patchpanel.core.detection.suspicion import SuspicionMeter
from patchpanel.core.events import Event, EventBus
from patchpanel.core.spatial.grid import Position
from patchpanel.core.world import Door


class Role(StrEnum):
    EMPLOYEE = "employee"
    IT_TECHNICIAN = "it_technician"
    SECURITY_GUARD = "security_guard"
    VISITOR = "visitor"
    CLEANER = "cleaner"


@dataclass(frozen=True)
class BadgeDoorCrossed(Event):
    npc_id: str
    role: Role
    door_id: str
    from_room: str
    to_room: str
    entrance: Position
    exit: Position


class BehaviorState(StrEnum):
    IDLE = "idle"
    WALKING = "walking"
    WORKING = "working"
    ON_BREAK = "on_break"
    PATROLLING = "patrolling"
    INVESTIGATING = "investigating"
    CHASING = "chasing"


@dataclass(frozen=True)
class Clothing:
    it_vest: bool = False
    visitor_badge: bool = False
    uniform: bool = False


@dataclass(kw_only=True)
class NPC(Actor):
    role: Role
    clothing: Clothing = Clothing()
    state: BehaviorState = BehaviorState.IDLE
    suspicion: SuspicionMeter = field(default_factory=SuspicionMeter)

    def move_through(self, door: Door, arrival_position: Position, events: EventBus) -> bool:
        room, entrance, badge_required = self.room_id, self.position, door.locked
        if not super().move_through(door, arrival_position, events):
            return False
        if badge_required:
            events.publish(BadgeDoorCrossed(self.id, self.role, door.id, room, self.room_id, entrance, self.position))
        return True

    def transition_to(self, target: BehaviorState) -> None:
        """Enter routine activities from idle or walking. End a chase in idle or investigation."""
        target = BehaviorState(target)
        if target == self.state:
            return
        if self.state is BehaviorState.CHASING:
            allowed = target in (BehaviorState.IDLE, BehaviorState.INVESTIGATING)
        elif target in (BehaviorState.WORKING, BehaviorState.ON_BREAK, BehaviorState.PATROLLING):
            allowed = self.state in (BehaviorState.IDLE, BehaviorState.WALKING)
        else:
            allowed = True
        if not allowed:
            raise ValueError(f"Cannot transition from {self.state.value} to {target.value}")
        self.state = target
