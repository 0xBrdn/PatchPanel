class_name ObjectiveList
extends VBoxContainer

signal objective_updated(objective_id: String, completed: bool)
signal collapsed_changed(collapsed: bool)

var palette: Theme
var collapsed: bool = false
var _objectives: Dictionary = {}
var _order: Array[String] = []
var _rows: Dictionary = {}


func toggle_collapsed() -> void:
	collapsed = not collapsed
	for row: Control in _rows.values():
		row.visible = not collapsed
	collapsed_changed.emit(collapsed)


func is_row_visible(id: String) -> bool:
	return _rows.has(id) and (_rows[id] as Control).visible


func set_objectives(items: Array[Dictionary]) -> void:
	for row: Control in _rows.values():
		remove_child(row)
		row.queue_free()
	_rows.clear()
	_objectives.clear()
	_order.clear()
	for item: Dictionary in items:
		var id: String = str(item.get("id", ""))
		if id.is_empty():
			continue
		var label_text: String = str(item.get("label", id))
		var done := bool(item.get("completed", false))
		_order.append(id)
		_objectives[id] = {
			"id": id,
			"label": label_text,
			"completed": done,
		}
		var row := Label.new()
		row.name = "Objective%d" % _order.size()
		row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_show_status(row,label_text,done)
		row.visible = not collapsed
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_rows[id] = row
		add_child(row)


func get_objective(id: String) -> Dictionary:
	return _objectives.get(id, {})


func total_count() -> int:
	return _order.size()


func get_all() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id: String in _order:
		var item: Dictionary = _objectives[id].duplicate()
		item["id"] = id
		out.append(item)
	return out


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
		if _rows.has(id):
			var row: Label = _rows[id]
			_show_status(row,str(_objectives[id]["label"]),done)
		objective_updated.emit(id, done)
	elif event_name == "MissionUpdated" and fields.has("objectives"):
		var raw: Variant = fields["objectives"]
		if typeof(raw) == TYPE_ARRAY:
			var typed: Array[Dictionary] = []
			for entry: Variant in raw:
				if typeof(entry) == TYPE_DICTIONARY:
					typed.append(entry)
			set_objectives(typed)

func _show_status(row: Label, content: String, done: bool) -> void:
	row.text = ("✓    " if done else "○    ") + content
	if palette:
		row.add_theme_color_override("font_color",palette.get_color("ok" if done else "text","Palette"))
