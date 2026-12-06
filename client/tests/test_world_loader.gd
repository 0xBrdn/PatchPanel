extends SceneTree

const WorldLoader := preload("res://world/world_loader.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var loader := WorldLoader.new()
	root.add_child(loader)

	var snapshot := {
		"type": "snapshot",
		"schema_version": 1,
		"seq": 0,
		"entities": [
			{"kind": "room", "id": "office", "fields": {"name": "Office", "floor": 0, "ambient_light": 0.9}},
			{"kind": "room", "id": "server_room", "fields": {"name": "Server Room", "floor": 1, "ambient_light": 0.3}},
			{"kind": "door", "id": "d1", "fields": {"room_a_id": "office", "room_b_id": "server_room", "locked": true, "required_badge_level": 2}},
			{"kind": "device", "id": "sw1", "fields": {"device_kind": "switch", "room_id": "server_room", "rack_id": "rack1", "monitor_on": true, "screen_locked": false}},
			{"kind": "actor", "id": "player", "fields": {"room_id": "office", "position": [0, 0]}},
		],
	}

	loader.load_snapshot(snapshot)
	var office := loader.get_room_node("office")
	var server_room := loader.get_room_node("server_room")
	var door := loader.get_door_node("d1")
	var sw1 := loader.get_device_node("sw1")

	assert(office != null and office.get_meta("room_name") == "Office")
	assert(server_room != null and is_equal_approx(server_room.position.y, 4.0))
	assert(door != null and door.get_meta("locked") == true and door.get_meta("required_badge_level") == 2)
	assert(sw1 != null and sw1.get_meta("device_kind") == "switch" and sw1.position == server_room.position)

	# Reloading clears old nodes cleanly.
	loader.load_snapshot({"type": "snapshot", "schema_version": 1, "seq": 1, "entities": []})
	assert(loader.get_room_node("office") == null)
	assert(loader.get_door_node("d1") == null)
	assert(loader.get_device_node("sw1") == null)

	quit(0)
