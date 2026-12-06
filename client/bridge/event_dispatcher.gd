class_name BridgeEventDispatcher
extends RefCounted

signal bridge_event(name: String, fields: Dictionary, seq: int)
signal cable_plugged(cable_id: String, port: Dictionary)
signal cable_unplugged(cable_id: String, port: Dictionary)
signal badge_scanned(door_id: String, granted: bool, fields: Dictionary)
signal door_accessed(door_id: String, granted: bool)
signal link_state_changed(port: Dictionary, link_up: bool)
signal alert_raised(witness_id: String, trigger: String, room_id: String, fields: Dictionary)
signal terminal_output(device_id: String, output: String, prompt: String, closed: bool)


func dispatch_message(message: Dictionary) -> bool:
	if str(message.get("type", "")) != "event":
		return false
	if int(message.get("schema_version", 0)) != 1:
		return false
	var seq: int = int(message.get("seq", -1))
	if seq < 0:
		return false
	var event_name: String = str(message.get("name", ""))
	if event_name.is_empty():
		return false
	var raw_fields: Variant = message.get("fields", {})
	var fields: Dictionary = raw_fields if typeof(raw_fields) == TYPE_DICTIONARY else {}

	bridge_event.emit(event_name, fields, seq)
	match event_name:
		"CablePlugged":
			cable_plugged.emit(str(fields.get("cable_id", "")), fields.get("port", {}))
		"CableUnplugged":
			cable_unplugged.emit(str(fields.get("cable_id", "")), fields.get("port", {}))
		"BadgeScanned":
			badge_scanned.emit(str(fields.get("door_id", "")), bool(fields.get("granted", false)), fields)
		"DoorAccessed":
			door_accessed.emit(str(fields.get("door_id", "")), bool(fields.get("granted", false)))
		"LinkStateChanged":
			link_state_changed.emit(fields.get("port", {}), bool(fields.get("link_up", false)))
		"AlertRaised":
			alert_raised.emit(
				str(fields.get("witness_id", "")),
				str(fields.get("trigger", "")),
				str(fields.get("room_id", "")),
				fields
			)
		"TerminalOutput":
			terminal_output.emit(
				str(fields.get("device_id", "")),
				str(fields.get("output", "")),
				str(fields.get("prompt", "")),
				bool(fields.get("closed", false))
			)
	return true
