class_name WorldLoader
extends Node3D

const Props := preload("res://props/props_v1.gd")
const Structure := preload("res://world/structure_builder.gd")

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
	var bounds: Array = fields.get("bounds", [])
	if bounds.size() == 4:
		var half := Vector3(float(bounds[2]), 0, float(bounds[3])) * 0.5
		node.position += Vector3(float(bounds[0]), 0, float(bounds[1])) + half
		var material := StandardMaterial3D.new()
		material.albedo_color = Color("#405267")
		var floor_mesh := BoxMesh.new()
		floor_mesh.size = Vector3(half.x * 2, 0.2, half.z * 2)
		var slab := MeshInstance3D.new()
		slab.mesh = floor_mesh
		slab.material_override = material
		slab.position.y = -0.1
		node.add_child(slab)
		node.add_child(Structure.build_wall_segment("BackWall", -half, Vector3(half.x, 0, -half.z), material))
		node.add_child(Structure.build_wall_segment("SideWall", -half, Vector3(-half.x, 0, half.z), material))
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
	var kind := str(fields.get("device_kind", ""))
	var node := Props.build_prop("switch_rack" if kind == "switch" else kind)
	node.name = id
	var room_id: String = str(fields.get("room_id", ""))
	if _rooms.has(room_id):
		node.position = (_rooms[room_id] as Node3D).position
	var tile: Array = fields.get("position", [])
	if tile.size() == 2:
		node.position.x = float(tile[0])
		node.position.z = float(tile[1])
	node.set_meta("device_kind", str(fields.get("device_kind", "")))
	node.set_meta("room_id", room_id)
	node.set_meta("rack_id", fields.get("rack_id", null))
	node.set_meta("monitor_on", bool(fields.get("monitor_on", true)))
	node.set_meta("screen_locked", bool(fields.get("screen_locked", false)))
	return node
