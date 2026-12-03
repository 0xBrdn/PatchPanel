from patchpanel.core.events import EventBus
from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.npc.goals import GoalStatus
from patchpanel.core.npc.routines import BreakRoutine, Patrol, PointOfInterest, Waypoint
from patchpanel.core.rng import RandomStreams
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid

GRID = TileGrid(((Tile(Surface.TILE),) * 4,) * 2)


def test_patrol_waits_at_waypoint_then_loops() -> None:
    guard = NPC("lee", "hall", (0, 0), role=Role.SECURITY_GUARD)
    patrol = Patrol(guard, (Waypoint((1, 0), 2), Waypoint((2, 0))), RandomStreams(1).stream("lee"))
    events = EventBus()
    for x in (1, 1, 1, 2, 1):
        patrol.advance(GRID, events)
        assert guard.position == (x, 0)
        assert guard.state is BehaviorState.PATROLLING


def test_seeded_deviations_replay() -> None:
    def visits(seed: int) -> list[tuple[int, int]]:
        guard = NPC("lee", "hall", (0, 0), role=Role.SECURITY_GUARD)
        patrol = Patrol(guard, (Waypoint((0, 0), alternatives=((1, 0),)),), RandomStreams(seed).stream("lee"))
        events = EventBus()
        result = []
        for _ in range(24):
            patrol.advance(GRID, events)
            result.append(guard.position)
        return result

    first = visits(42)
    assert set(first) == {(0, 0), (1, 0)}
    assert visits(42) == first
    assert visits(43) != first


def test_break_capacity_is_reserved_during_approach_and_released_after_dwell() -> None:
    coffee = PointOfInterest("coffee", ((2, 0),))
    lee = NPC("lee", "hall", (0, 0), role=Role.EMPLOYEE)
    kim = NPC("kim", "hall", (2, 1), role=Role.CLEANER)
    first, second = BreakRoutine(lee, coffee, 2), BreakRoutine(kim, coffee, 1)
    events = EventBus()
    assert first.advance(GRID, events) is GoalStatus.MOVING
    assert second.advance(GRID, events) is GoalStatus.WAITING
    assert kim.position == (2, 1)
    assert first.advance(GRID, events) is GoalStatus.WAITING
    assert lee.state is BehaviorState.ON_BREAK
    assert first.advance(GRID, events) is GoalStatus.WAITING
    assert first.advance(GRID, events) is GoalStatus.ARRIVED
    assert lee.state is BehaviorState.IDLE
    assert second.advance(GRID, events, occupied={lee.position}) is GoalStatus.WAITING
    assert kim.position == (2, 1)
    assert lee.step((3, 0), GRID, events)
    second.advance(GRID, events)
    assert kim.position == (2, 0)
    assert kim.state is BehaviorState.ON_BREAK


def test_interrupted_break_frees_its_place() -> None:
    vending = PointOfInterest("vending", ((1, 0),))
    npc = NPC("lee", "hall", (0, 0), role=Role.EMPLOYEE)
    routine = BreakRoutine(npc, vending, 5)
    events = EventBus()
    routine.advance(GRID, events)
    npc.transition_to(BehaviorState.INVESTIGATING)
    assert routine.advance(GRID, events) is GoalStatus.BLOCKED
    assert npc.state is BehaviorState.INVESTIGATING
    assert vending.reserve("kim", set()) == (1, 0)
