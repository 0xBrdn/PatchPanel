class_name WorldLoader
extends Node3D

var _rooms: Dictionary = {}
var _doors: Dictionary = {}
var _devices: Dictionary = {}

var _rooms_root: Node3D
var _doors_root: Node3D
var _devices_root: Node3D


func _init() -> void:
	_rooms_root = Node3D.new()
	_rooms_root.name = "Rooms"
	add_child(_rooms_root)

	_doors_root = Node3D.new()
	_doors_root.name = "Doors"
	add_child(_doors_root)

	_devices_root = Node3D.new()
	_devices_root.name = "Devices"
	add_child(_devices_root)


func clear_world() -> void:
	for container: Node3D in [_rooms_root, _doors_root, _devices_root]:
		for child in container.get_children():
			container.remove_child(child)
			child.queue_free()
	_rooms.clear()
	_doors.clear()
	_devices.clear()


func load_snapshot(snapshot: Dictionary) -> void:
	clear_world()
	var entities: Array = snapshot.get("entities", [])
	var room_index := 0
	for raw: Variant in entities:
		if typeof(raw) != TYPE_DICTIONARY:
			continue
		var entity: Dictionary = raw
		var kind: String = str(entity.get("kind", ""))
		var id: String = str(entity.get("id", ""))
		var fields: Dictionary = entity.get("fields", {})
		if kind == "room":
			var node := _build_room(id, fields, room_index)
			_rooms[id] = node
			_rooms_root.add_child(node)
			room_index += 1
		elif kind == "door":
			var node := _build_door(id, fields)
			_doors[id] = node
			_doors_root.add_child(node)
		elif kind == "device":
			var node := _build_device(id, fields)
			_devices[id] = node
			_devices_root.add_child(node)


func get_room_node(id: String) -> Node3D:
	return _rooms.get(id, null)


func get_door_node(id: String) -> Node3D:
	return _doors.get(id, null)


func get_device_node(id: String) -> Node3D:
	return _devices.get(id, null)


func _build_room(id: String, fields: Dictionary, index: int) -> Node3D:
	var node := Node3D.new()
	node.name = id
	var floor_num: int = int(fields.get("floor", 0))
	node.position = Vector3(index * 12.0, floor_num * 4.0, 0.0)
	node.set_meta("room_name", str(fields.get("name", id)))
	node.set_meta("building_id", str(fields.get("building_id", "main")))
	node.set_meta("floor", floor_num)
	node.set_meta("ambient_light", float(fields.get("ambient_light", 1.0)))
	return node


func _build_door(id: String, fields: Dictionary) -> Node3D:
	var node := Node3D.new()
	node.name = id
	node.set_meta("room_a_id", str(fields.get("room_a_id", "")))
	node.set_meta("room_b_id", str(fields.get("room_b_id", "")))
	node.set_meta("locked", bool(fields.get("locked", false)))
	node.set_meta("required_badge_level", int(fields.get("required_badge_level", 1)))
	return node


func _build_device(id: String, fields: Dictionary) -> Node3D:
	var node := Node3D.new()
	node.name = id
	var room_id: String = str(fields.get("room_id", ""))
	if _rooms.has(room_id):
		node.position = (_rooms[room_id] as Node3D).position
	node.set_meta("device_kind", str(fields.get("device_kind", "")))
	node.set_meta("room_id", room_id)
	node.set_meta("rack_id", fields.get("rack_id", null))
	node.set_meta("monitor_on", bool(fields.get("monitor_on", true)))
	node.set_meta("screen_locked", bool(fields.get("screen_locked", false)))
	return node
