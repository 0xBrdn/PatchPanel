from patchpanel.core.actor import Badge
from patchpanel.core.events import DoorAccessed, EventBus
from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.npc.goals import GoalExecutor, GoalStatus
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.world import Door

FLOOR = Tile(Surface.TILE)


def test_executor_retries_locked_door_when_badge_changes() -> None:
    grid = TileGrid(((FLOOR,) * 3,))
    npc = NPC("lee", "hall", (0, 0), role=Role.EMPLOYEE)
    goal = GoalExecutor(npc, (2, 0))
    doors = {(1, 0): Door("lab-door", "hall", "lab", locked=True, required_badge_level=2)}
    events = EventBus()
    attempts: list[DoorAccessed] = []
    events.subscribe(DoorAccessed, attempts.append)
    assert goal.advance(grid, events, doors=doors) is GoalStatus.BLOCKED
    assert (npc.room_id, npc.position) == ("hall", (0, 0))
    npc.inventory.append(Badge("staff", 2))
    assert goal.advance(grid, events, doors=doors) is GoalStatus.MOVING
    assert (npc.room_id, npc.position, npc.state) == ("lab", (1, 0), BehaviorState.WALKING)
    assert attempts == [DoorAccessed("lab-door", True)]
    assert goal.advance(grid, events, doors=doors) is GoalStatus.ARRIVED
    assert (npc.position, npc.state) == ((2, 0), BehaviorState.IDLE)


def test_yield_then_detour_around_a_stationary_actor() -> None:
    grid = TileGrid(((FLOOR,) * 3,) * 2)
    npc = NPC("kim", "office", (0, 0), role=Role.CLEANER)
    goal = GoalExecutor(npc, (2, 0))
    events = EventBus()
    occupied = {(1, 0)}
    assert goal.advance(grid, events, occupied=occupied) is GoalStatus.WAITING
    assert npc.position == (0, 0)
    for position in ((0, 1), (1, 1), (2, 1)):
        assert goal.advance(grid, events, occupied=occupied) is GoalStatus.MOVING
        assert npc.position == position
    assert goal.advance(grid, events, occupied=occupied) is GoalStatus.ARRIVED


def test_blocked_corridor_recovers_when_occupant_leaves() -> None:
    grid = TileGrid(((FLOOR, FLOOR),))
    npc = NPC("kim", "office", (0, 0), role=Role.CLEANER)
    goal = GoalExecutor(npc, (1, 0))
    events = EventBus()
    assert goal.advance(grid, events, occupied={(1, 0)}) is GoalStatus.WAITING
    assert goal.advance(grid, events, occupied={(1, 0)}) is GoalStatus.BLOCKED
    assert goal.advance(grid, events, occupied={(0, 0)}) is GoalStatus.ARRIVED
    assert npc.position == (1, 0)
