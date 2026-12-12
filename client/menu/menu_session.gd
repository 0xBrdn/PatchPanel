class_name MenuSession
extends RefCounted
## Static hand-off between the menu scene and the gameplay scene.
## The gameplay scene (res://scenes/main.tscn) starts/connects the Python sidecar itself.

const GAMEPLAY_SCENE := "res://scenes/main.tscn"
const PROGRESS_PATH := "user://campaign_progress.json"
const MENU_SCENE := "res://menu/main_menu.tscn"

static var mode: String = ""
static var mission_id: String = ""
static var scenario: String = ""
static var sandbox_options: Dictionary = {}
static var role: String = "blue"
static var start_overlay: String = ""
static var pending_debrief: Dictionary = {}


static func begin_mission(id: String, selected_role: String = "blue", scenario_rel: String = "") -> void:
	mode = "mission"
	mission_id = id
	scenario = scenario_rel
	role = selected_role
	sandbox_options = {}


static func begin_sandbox(options: Dictionary, selected_role: String = "blue") -> void:
	mode = "sandbox"
	mission_id = ""
	scenario = "scenarios/sandbox/office.yaml"
	role = selected_role
	sandbox_options = options.duplicate(true)


static func scenario_or_default() -> String:
	if scenario.is_empty():
		return "scenarios/campaign/01-small-office-lan-and-cabling.yaml"
	return scenario


static func load_progress() -> Dictionary:
	if FileAccess.file_exists(PROGRESS_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PROGRESS_PATH))
		if typeof(parsed) == TYPE_DICTIONARY:
			return parsed
	return {}


## Persist a finished mission (score 0..100, stealth 0..100); unlocks follow `requires`.
static func record_result(id: String, score: int, stealth: int, completed: bool) -> void:
	if id.is_empty():
		return
	var data := load_progress()
	var entry: Dictionary = data.get(id, {})
	entry["completed"] = bool(entry.get("completed", false)) or completed
	entry["best_score"] = maxi(int(entry.get("best_score", 0)), score)
	entry["best_stealth"] = maxi(int(entry.get("best_stealth", 0)), stealth)
	data[id] = entry
	var f := FileAccess.open(PROGRESS_PATH, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(data))


static func take_pending_debrief() -> Dictionary:
	var data := pending_debrief
	pending_debrief = {}
	return data


static func reset() -> void:
	mode = ""
	mission_id = ""
	scenario = ""
	start_overlay = ""
	sandbox_options = {}
	pending_debrief = {}
