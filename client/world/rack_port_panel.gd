class_name RackPortPanel
extends RefCounted

signal drag_started(from_port: String)
signal lead_patched(cable_id: String, from_port: String, to_port: String)

var dragging_from: String = ""
var dragging_cable_id: String = ""
var next_seq: int = 0

var _ports: Dictionary = {}


func register_port(port_key: String, label: String, vlan: int, state: String) -> void:
	if port_key.is_empty():
		return
	_ports[port_key] = {
		"port_key": port_key,
		"label": label,
		"vlan": vlan,
		"state": state,
	}


func get_port_info(port_key: String) -> Dictionary:
	return _ports.get(port_key, {})


func begin_drag(port_key: String, cable_id: String = "lead") -> bool:
	if not _ports.has(port_key) or cable_id.is_empty():
		return false
	dragging_from = port_key
	dragging_cable_id = cable_id
	drag_started.emit(port_key)
	return true


func cancel_drag() -> void:
	dragging_from = ""
	dragging_cable_id = ""


func complete_drag(to_port: String) -> Dictionary:
	if dragging_from.is_empty() or not _ports.has(to_port) or to_port == dragging_from:
		cancel_drag()
		return {}
	var from_port := dragging_from
	var cable_id := dragging_cable_id
	cancel_drag()
	lead_patched.emit(cable_id, from_port, to_port)
	var parts := to_port.split(":", true, 1)
	var port_ref := {"owner_id": parts[0], "port_id": parts[1] if parts.size() > 1 else null}
	var cmd := {
		"type": "command",
		"schema_version": 1,
		"seq": next_seq,
		"action": {
			"type": "plug",
			"cable_id": cable_id,
			"port": port_ref,
		},
	}
	next_seq += 1
	return cmd
