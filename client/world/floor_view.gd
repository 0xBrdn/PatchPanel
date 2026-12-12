extends RefCounted
## A cutaway at one elevation. The authoritative store retains the whole tower.
const Store := preload("res://bridge/state_store.gd")
var level := 0
var rooms := {}
var bounds := Rect2()
var ports := {}
var _racks := {}
var _devices := {}
var _store: Store


func _init(store: Store, floor_number: int) -> void:
	_store = store
	level = floor_number
	for entry in store.entities_of_kind("room"):
		if int(entry.fields.get("floor", 0)) == level:
			rooms[entry.id] = true
			var rect: Array = entry.fields.get("bounds", [])
			if rect.size() == 4:
				# Tile coordinates refer to centres, matching WorldLoader's slab edges.
				var footprint := Rect2(rect[0]-.5, rect[1]-.5, rect[2], rect[3])
				bounds = bounds.merge(footprint) if bounds.has_area() else footprint
	for entry in store.entities_of_kind("device"):
		if rooms.has(entry.fields.get("room_id")):
			_devices[entry.id] = true
			if entry.fields.get("rack_id") != null:
				_racks[entry.fields.rack_id] = true
	for entry in store.entities_of_kind("port"):
		var f: Dictionary = entry.fields
		if rooms.has(f.get("room_id")) or _devices.has(f.get("owner_id")) or _racks.has(f.get("rack_id")):
			ports[entry.id] = true


func includes(kind: String, id: String, fields: Dictionary) -> bool:
	match kind:
		"room":
			return rooms.has(id)
		"door":
			return rooms.has(fields.get("room_a_id")) and rooms.has(fields.get("room_b_id"))
		"actor":
			return rooms.has(fields.get("room_id"))
		"device":
			return _devices.has(id)
		"port":
			return ports.has(id)
		"camera":
			return int(fields.get("floor", 0)) == level
		"cable":
			for endpoint: Dictionary in fields.endpoints:
				if not ports.has(preload("res://cables/cable_renderer.gd")._endpoint_key(endpoint)):
					return false
			return true
	return false


func entities_of_kind(kind: String) -> Array[Dictionary]:
	var selected: Array[Dictionary] = []
	for entry in _store.entities_of_kind(kind):
		if includes(kind, entry.id, entry.fields):
			selected.append(entry)
	return selected


func snapshot() -> Dictionary:
	var entities := []
	for kind in ["room", "door", "device", "port", "actor", "camera"]:
		entities.append_array(entities_of_kind(kind))
	return {"entities": entities}
