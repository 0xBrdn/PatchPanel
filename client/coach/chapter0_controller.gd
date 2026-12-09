class_name Chapter0Controller
extends Node

signal step_changed(step_id: String, index: int)
signal step_completed(step_id: String)
signal chapter_completed
signal feedback_requested(message: String)

const STEP_IDS: Array[String] = [
	"look_around",
	"open_inventory",
	"approach_rack",
	"plug_cable",
	"open_terminal",
	"type_enable",
	"set_vlan",
	"confirm_link",
]

const STEP_HINTS: Dictionary = {
	"look_around": "Use the stick or WASD to move and look",
	"open_inventory": "Press I to open your inventory",
	"approach_rack": "Walk to the network rack in the office",
	"plug_cable": "Select a lead and plug it into jack J1",
	"open_terminal": "Interact with SW1 to open its terminal",
	"type_enable": "Type enable then press Enter",
	"set_vlan": "Configure Gi0/1 as access VLAN 20",
	"confirm_link": "Verify desk-pc eth0 is up on VLAN 20",
}

var _index: int = 0
var _done: Dictionary = {}
var _started: bool = false
var _finished: bool = false


func start() -> void:
	_index = 0
	_done.clear()
	_started = true
	_finished = false
	_emit_current()


func is_started() -> bool:
	return _started


func is_finished() -> bool:
	return _finished


func current_step_id() -> String:
	if _finished or _index >= STEP_IDS.size():
		return ""
	return STEP_IDS[_index]


func current_index() -> int:
	return _index


func current_hint() -> String:
	var id := current_step_id()
	return str(STEP_HINTS.get(id, ""))


func step_count() -> int:
	return STEP_IDS.size()


func handle_event(event_name: String, _payload: Dictionary = {}) -> void:
	if not _started or _finished:
		return
	var expected := current_step_id()
	if expected.is_empty():
		return
	if not _event_matches(expected, event_name):
		return
	_complete_current()


func skip_to_end() -> void:
	if _finished:
		return
	while not _finished:
		_complete_current()


func _event_matches(step_id: String, event_name: String) -> bool:
	match step_id:
		"look_around":
			return event_name in ["moved", "look"]
		"open_inventory":
			return event_name == "inventory_opened"
		"approach_rack":
			return event_name in ["near_rack", "rack_focused"]
		"plug_cable":
			return event_name in ["cable_plugged", "link_up"]
		"open_terminal":
			return event_name == "terminal_opened"
		"type_enable":
			return event_name in ["command_enable", "terminal_enable"]
		"set_vlan":
			return event_name in ["vlan_assigned", "access_vlan"]
		"confirm_link":
			return event_name in ["objective_complete", "link_confirmed"]
		_:
			return false


func _complete_current() -> void:
	var id := current_step_id()
	if id.is_empty():
		return
	_done[id] = true
	step_completed.emit(id)
	feedback_requested.emit("Step complete: %s" % id)
	_index += 1
	if _index >= STEP_IDS.size():
		_finished = true
		chapter_completed.emit()
		feedback_requested.emit("Day One complete")
	else:
		_emit_current()


func _emit_current() -> void:
	var id := current_step_id()
	if id.is_empty():
		return
	step_changed.emit(id, _index)
	feedback_requested.emit(current_hint())
