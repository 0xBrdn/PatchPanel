from patchpanel.bridge.schema import Entity, Snapshot
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import PortRef as CorePortRef
from patchpanel.core.npc import NPC
from patchpanel.core.scenario import MapLayout
from patchpanel.core.topology import World

SCHEMA_VERSION = 1


def _room_locations(world: World) -> dict[str, tuple[str, int]]:
    if world.campus is None:
        return {}
    return {
        room_id: (building.id, floor.number)
        for building in world.campus.buildings
        for floor in building.floors
        for room_id in floor.room_ids
    }


def _room_entities(world: World) -> list[Entity]:
    locations = _room_locations(world)
    lifts = {}
    if world.campus:
        for car in world.campus.elevators:
            stops = [world.campus.landing_room(p) for p in car.landings]
            layout = car.layout()
            for landing, room_id in zip(car.landings, stops, strict=True):
                lifts[room_id] = {
                    "id": car.id,
                    "tile": [landing.x, landing.y],
                    "stops": stops,
                    "door_seconds": layout.door_ticks * world.clock.tick_seconds,
                    "seconds_per_floor": layout.ticks_per_floor * world.clock.tick_seconds,
                }
    entities: list[Entity] = []
    for room in sorted(world.rooms, key=lambda item: item.id):
        building_id, floor_number = locations.get(room.id, ("main", 0))
        sources = [
            {
                "position": [source.position[0], source.position[1]],
                "radius_tiles": source.radius_tiles,
                "intensity": source.intensity,
            }
            for source in room.lighting.sources
        ]
        entities.append(
            Entity(
                kind="room",
                id=room.id,
                fields={
                    "name": room.name,
                    "building_id": building_id,
                    "floor": floor_number,
                    **({"lift": lifts[room.id]} if room.id in lifts else {}),
                    "ambient_light": room.lighting.ambient,
                    "light_sources": sources,
                },
            )
        )
    return entities


def _door_entities(world: World) -> list[Entity]:
    return [
        Entity(
            kind="door",
            id=door.id,
            fields={
                "room_a_id": door.room_a_id,
                "room_b_id": door.room_b_id,
                "locked": door.locked,
                "required_badge_level": door.required_badge_level,
            },
        )
        for door in sorted(world.doors, key=lambda item: item.id)
    ]


def _device_entities(world: World) -> list[Entity]:
    return [
        Entity(
            kind="device",
            id=device.id,
            fields={
                "device_kind": device.kind,
                "room_id": device.room_id,
                "rack_id": device.rack_id,
                "monitor_on": device.monitor_on,
                "screen_locked": device.screen_locked,
            },
        )
        for device in sorted(world.devices, key=lambda item: item.id)
    ]


def _port_entities(world: World) -> list[Entity]:
    entities: list[Entity] = []
    for device in world.devices:
        for iface in device.interfaces:
            cable = world.cabling.cable_at(CorePortRef(device.id, iface.id))
            entities.append(
                Entity(
                    kind="port",
                    id=f"{device.id}:{iface.id}",
                    fields={
                        "port_kind": "interface",
                        "owner_id": device.id,
                        "port_id": iface.id,
                        "speed_mbps": iface.speed_mbps,
                        "mac_address": iface.mac_address,
                        "admin_up": iface.admin_up,
                        "link_up": iface.link_up,
                        "cable_id": cable.id if cable is not None else None,
                    },
                )
            )
    for jack in world.wall_jacks:
        cable = world.cabling.cable_at(CorePortRef(jack.id))
        entities.append(
            Entity(
                kind="port",
                id=jack.id,
                fields={
                    "port_kind": "wall_jack",
                    "owner_id": jack.id,
                    "port_id": None,
                    "room_id": jack.room_id,
                    "admin_up": jack.admin_up,
                    "cable_id": cable.id if cable is not None else None,
                },
            )
        )
    for panel in world.panels:
        for front_port, jack_id in panel.wall_jack_by_front_port.items():
            cable = world.cabling.cable_at(CorePortRef(panel.id, front_port))
            entities.append(
                Entity(
                    kind="port",
                    id=f"{panel.id}:{front_port}",
                    fields={
                        "port_kind": "patch_panel",
                        "owner_id": panel.id,
                        "port_id": front_port,
                        "rack_id": panel.rack_id,
                        "wall_jack_id": jack_id,
                        "cable_id": cable.id if cable is not None else None,
                    },
                )
            )
    return sorted(entities, key=lambda item: item.id)


def _cable_entities(world: World) -> list[Entity]:
    cables_by_id: dict[str, EthernetCable] = {cable.id: cable for cable in world.cables}
    for actor in world.actors:
        for item in actor.inventory:
            if isinstance(item, EthernetCable):
                cables_by_id.setdefault(item.id, item)
    for cable in world.cabling.connected_cables():
        cables_by_id.setdefault(cable.id, cable)

    entities: list[Entity] = []
    for cable_id in sorted(cables_by_id):
        cable = cables_by_id[cable_id]
        endpoints = [
            {"owner_id": port.owner_id, "port_id": port.port_id}
            for port in world.cabling.ports_for(cable)
        ]
        entities.append(
            Entity(
                kind="cable",
                id=cable.id,
                fields={"endpoints": endpoints},
            )
        )
    return entities


def _actor_entities(world: World) -> list[Entity]:
    entities: list[Entity] = []
    for actor in sorted(world.actors, key=lambda item: item.id):
        fields: dict[str, object] = {
            "room_id": actor.room_id,
            "position": [actor.position[0], actor.position[1]],
            "movement_mode": actor.movement_mode.value,
            "in_transit": actor.in_transit,
            "is_npc": isinstance(actor, NPC),
        }
        if actor.inventory:
            fields["inventory"] = [{"id": item.id, "kind": "cable" if isinstance(item, EthernetCable)
                                    else type(item).__name__} for item in actor.inventory]
        if isinstance(actor, NPC):
            fields["role"] = actor.role.value
            fields["state"] = actor.state.value
        entities.append(Entity(kind="actor", id=actor.id, fields=fields))
    return entities


def build_snapshot(world: World, seq: int = 0, *, layout: MapLayout | None = None) -> Snapshot:
    """Build a versioned bridge Snapshot from the current simulation world."""
    if seq < 0:
        raise ValueError("Sequence number must be nonnegative")
    entities = (
        *_room_entities(world),
        *_door_entities(world),
        *_device_entities(world),
        *_port_entities(world),
        *_cable_entities(world),
        *_actor_entities(world),
    )
    if layout is not None:
        for entity in entities:
            if entity.kind == "room" and entity.id in layout.rooms:
                entity.fields["bounds"] = list(layout.rooms[entity.id])
                if entity.id in layout.break_fixtures:
                    entity.fields["fixtures"] = {k: list(v) for k, v in layout.break_fixtures[entity.id].items()}
            elif entity.kind == "door" and entity.id in layout.doors:
                entity.fields["position"] = list(layout.doors[entity.id])
            elif entity.kind == "port":
                if entity.id in layout.jacks:
                    entity.fields["position"] = list(layout.jacks[entity.id])
                elif entity.fields.get("rack_id") in layout.racks:
                    entity.fields["position"] = list(layout.racks[entity.fields["rack_id"]])
            elif entity.kind == "device":
                position = layout.host_tiles.get(entity.id) or layout.racks.get(str(entity.fields["rack_id"]))
                if position is not None:
                    entity.fields["position"] = list(position)
    return Snapshot(SCHEMA_VERSION, seq, entities)
