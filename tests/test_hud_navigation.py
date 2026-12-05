import pygame

from patchpanel.core.actor import Actor
from patchpanel.core.clock import SimClock
from patchpanel.core.floors import Building, Campus, Elevator, Floor, FloorPosition, Stairs
from patchpanel.core.npc import NPC, Role
from patchpanel.core.topology import World
from patchpanel.core.world import Room
from patchpanel.ui.floor_travel import travel_options
from patchpanel.ui.hud import draw_minimap
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.theme import ERROR


def two_floors() -> World:
    clock = SimClock()
    hall = FloorPosition("west", 0, 3, 5)
    lab = FloorPosition("west", 1, 2, 1)
    lift = Elevator("lift", (hall, lab), clock, ticks_per_floor=1, door_ticks=2)
    campus = Campus((Building("west", (Floor(0, ("hall",)), Floor(1, ("lab",)))),),
                    (Stairs("stairs", hall, lab, 1),), (lift,))
    return World([Room("hall", "Hall"), Room("lab", "Lab")], campus=campus, clock=clock)


def test_landing_options_follow_actor_and_elevator_state() -> None:
    world = two_floors()
    actor = Actor("player", "hall", (3, 5))
    assert travel_options(world, "lab", actor.position) == []
    stairs, elevator = travel_options(world, actor.room_id, actor.position)
    assert stairs.label == "[T] Take stairs to floor 1"
    assert elevator.label == "[T] Call elevator for floor 1"
    assert elevator.use(world, actor)
    assert elevator.label == "[T] Ride to floor 1"
    assert elevator.use(world, actor)
    for _ in range(3):
        world.clock.advance()
    stairs, _ = travel_options(world, actor.room_id, actor.position)
    assert stairs.label == "[T] Take stairs to floor 0"
    assert stairs.use(world, actor)
    world.clock.advance()
    assert (actor.room_id, actor.position) == ("hall", (3, 5))


def test_minimap_only_marks_suspicious_npcs_on_current_floor() -> None:
    world = two_floors()
    npc = NPC(id="guard", room_id="lab", position=(5, 5), role=Role.SECURITY_GUARD)
    npc.suspicion.accumulate(80)
    world.actors.append(npc)
    layout = RoomMap(world, {key: pygame.Rect(0, 0, 10, 10) for key in ("hall", "lab")}, {}, {}, {})
    pygame.font.init()
    font = pygame.font.Font(None, 18)
    screen = pygame.Surface((300, 180))
    for room, red in [("lab", True), ("hall", False)]:
        draw_minimap(screen, font, layout, room, (1, 1), 0)
        assert bool(pygame.mask.from_threshold(screen, ERROR, (1, 1, 1, 255)).count()) == red
