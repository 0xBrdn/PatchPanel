from pathlib import Path

import yaml

from patchpanel.core.cabling import PortRef
from patchpanel.core.floors import Campus, ElevatorState
from patchpanel.core.topology import load_world, save_world


def test_campus_connectors_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "campus.yaml"
    path.write_text("""\
schema_version: 2
rooms: [{id: lot, name: Parking}, {id: hall, name: Hall}, {id: lab, name: Lab}]
doors: [&gate {id: gate, room_a_id: lot, room_b_id: hall, locked: true}]
wall_jacks: [{id: a, room_id: hall}, {id: b, room_id: lab}]
risers: [{id: shaft, jack_a_id: a, jack_b_id: b}]
cables: [{id: lead, ports: [{owner_id: pc, port_id: eth0}, {owner_id: a}]}]
devices: [{id: pc, kind: host, room_id: hall, interfaces: [{id: eth0, speed_mbps: 1000}]}]
campus:
  buildings:
    - id: west
      floors: [{number: 0, room_ids: [lot, hall]}, {number: 2, room_ids: [lab]}]
      outdoor_zones: [{room_id: lot, kind: parking}]
      fences: [{room_a_id: lot, room_b_id: hall, gate: *gate}]
  stairs:
    - id: steps
      start: &hall {building_id: west, floor_number: 0, x: 1, y: 1, room_id: hall}
      end: &lab {building_id: west, floor_number: 2, x: 3, y: 4, room_id: lab}
      traversal_ticks: 4
      noisy: false
  elevators:
    - id: lift
      landings: [*hall, *lab]
      ticks_per_floor: 2
      door_ticks: 1
      badge_levels: {2: 3}
""", encoding="utf-8")
    world = load_world(path)
    saved = tmp_path / "saved.yaml"
    save_world(world, saved)
    restored = load_world(saved)
    campus = restored.campus
    assert campus is not None and world.campus is not None
    assert campus.buildings == world.campus.buildings
    assert campus.buildings[0].fences[0].gate is restored.doors[0]
    assert campus.stairs == world.campus.stairs
    assert restored.risers == world.risers
    assert restored.cabling.trace_path(PortRef("pc", "eth0"))[-1] == PortRef("b")
    car, = campus.elevators
    assert not car.select_floor(2, badge_level=2)
    assert car.select_floor(2, badge_level=3)
    for _ in range(4):
        restored.clock.advance()
    assert (car.current_floor, car.state) == (2, ElevatorState.DOORS_OPEN)
    car.set_maintenance(True)
    save_world(restored, saved)
    reloaded = load_world(saved)
    assert reloaded.campus.elevators[0].layout() == car.layout()


def test_shipped_v1_map_survives_v2_export(tmp_path: Path) -> None:
    path = Path(__file__).resolve().parents[1] / "scenarios/campaign/maps/small-office.yaml"
    world = load_world(path)
    assert world.campus == Campus.single_floor(tuple(room.id for room in world.rooms))
    saved = tmp_path / "small-office.yaml"
    save_world(world, saved)
    assert yaml.safe_load(saved.read_text(encoding="utf-8"))["schema_version"] == 2
    assert load_world(saved) == world
