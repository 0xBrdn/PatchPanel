class_name ObjectiveList
extends VBoxContainer

signal objective_updated(objective_id: String, completed: bool)

var _objectives: Dictionary = {}
var _order: Array[String] = []


func set_objectives(items: Array[Dictionary]) -> void:
	_objectives.clear()
	_order.clear()
	for item: Dictionary in items:
		var id: String = str(item.get("id", ""))
		if id.is_empty():
			continue
		_order.append(id)
		_objectives[id] = {
			"id": id,
			"label": str(item.get("label", id)),
			"completed": bool(item.get("completed", false)),
		}


func get_objective(id: String) -> Dictionary:
	return _objectives.get(id, {})


func total_count() -> int:
	return _order.size()


func completed_count() -> int:
	var count := 0
	for id: String in _order:
		if bool(_objectives[id].get("completed", false)):
			count += 1
	return count


func apply_event(event_name: String, fields: Dictionary) -> void:
	if event_name == "ObjectiveCompleted" or event_name == "ObjectiveUpdated":
		var id: String = str(fields.get("objective_id", fields.get("id", "")))
		if not _objectives.has(id):
			return
		var done := bool(fields.get("completed", true))
		_objectives[id]["completed"] = done
		objective_updated.emit(id, done)
	elif event_name == "MissionUpdated" and fields.has("objectives"):
		var raw: Variant = fields["objectives"]
		if typeof(raw) == TYPE_ARRAY:
			var typed: Array[Dictionary] = []
			for entry: Variant in raw:
				if typeof(entry) == TYPE_DICTIONARY:
					typed.append(entry)
			set_objectives(typed)
