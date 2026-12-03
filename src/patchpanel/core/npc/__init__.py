from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.actor import Actor


class Role(StrEnum):
    EMPLOYEE = "employee"
    IT_TECHNICIAN = "it_technician"
    SECURITY_GUARD = "security_guard"
    VISITOR = "visitor"
    CLEANER = "cleaner"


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
