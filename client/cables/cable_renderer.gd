class_name CableRenderer
extends Node3D

const RoutedCable := preload("res://cables/routed_cable.gd")

var _cables: Dictionary = {}


func clear_cables() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_cables.clear()


func is_plugged(cable_id: String) -> bool:
	return _cables.has(cable_id)


func get_cable_node(cable_id: String) -> Node3D:
	return _cables.get(cable_id, null)


func sync_from_entities(cables: Array[Dictionary], port_positions: Dictionary, vlan_by_cable: Dictionary = {}) -> void:
	clear_cables()
	for entry: Dictionary in cables:
		var cable_id: String = str(entry.get("id", ""))
		var fields: Dictionary = entry.get("fields", {})
		var endpoints: Array = fields.get("endpoints", [])
		if cable_id.is_empty() or endpoints.size() < 2:
			continue
		var key_a := _endpoint_key(endpoints[0])
		var key_b := _endpoint_key(endpoints[1])
		if not port_positions.has(key_a) or not port_positions.has(key_b):
			continue
		var p_a: Vector3 = port_positions[key_a]
		var p_b: Vector3 = port_positions[key_b]
		var cable := RoutedCable.new()
		cable.name = cable_id
		cable.route = PackedVector3Array([p_a, Vector3(p_a.x, p_a.y, p_b.z), p_b])
		cable.vlan_slot = posmod(int(vlan_by_cable.get(cable_id, 0)), 8)
		cable.traffic = 0.6
		_cables[cable_id] = cable
		add_child(cable)


static func _endpoint_key(ep: Dictionary) -> String:
	var owner_id: String = str(ep.get("owner_id", ""))
	var port_id: Variant = ep.get("port_id", null)
	if port_id == null or str(port_id).is_empty():
		return owner_id
	return "%s:%s" % [owner_id, str(port_id)]
