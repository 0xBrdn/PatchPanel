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


static func load_progress(path: String = PROGRESS_PATH) -> Dictionary:
	if FileAccess.file_exists(path):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if typeof(parsed) == TYPE_DICTIONARY:
			return parsed
	return {}


## Keep legacy progress keys intact. Failed operations count as attempts only.
static func record_result(id: String, score: int, stealth: int, completed: bool,
		operation: Dictionary = {}, path: String = PROGRESS_PATH) -> bool:
	if id.is_empty():
		return true
	var data: Dictionary = {}
	if FileAccess.file_exists(path):
		# Never overwrite an unreadable or truncated save.
		var parsed := JSON.new()
		if parsed.parse(FileAccess.get_file_as_string(path)) != OK or not parsed.data is Dictionary:
			return false
		data = parsed.data
	if not data.get(id, {}) is Dictionary:
		return false
	var entry: Dictionary = data.get(id, {})
	entry["completed"] = bool(entry.get("completed", false)) or completed
	if completed or operation.is_empty():
		entry["best_score"] = maxi(int(entry.get("best_score", 0)), score)
		entry["best_stealth"] = maxi(int(entry.get("best_stealth", 0)), stealth)
	if not operation.is_empty():
		entry["attempts"] = int(entry.get("attempts", 0)) + 1
		entry["wins"] = int(entry.get("wins", 0)) + int(completed)
		if operation.has("medal"):
			entry["medal"] = operation.medal
	data[id] = entry
	return _write_progress(path, data)


static func _write_progress(path: String, data: Dictionary) -> bool:
	var pending := ProjectSettings.globalize_path(path + ".pending")
	var f := FileAccess.open(pending, FileAccess.WRITE)
	if not f:
		return false
	f.store_string(JSON.stringify(data))
	f.flush()
	var ok := f.get_error() == OK
	f.close()
	return ok and DirAccess.rename_absolute(pending, ProjectSettings.globalize_path(path)) == OK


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
