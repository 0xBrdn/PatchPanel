class_name DecorCatalogLoader
extends RefCounted

signal load_warning(message: String)

const PLACEHOLDER_ID := "placeholder_prop"

var _entries: Dictionary = {}
var _valid: bool = false


func load_from_dictionary(data: Dictionary) -> bool:
	_entries.clear()
	_valid = false
	var items: Variant = data.get("props", data.get("assets", []))
	if typeof(items) != TYPE_ARRAY:
		load_warning.emit("catalog missing props array")
		_ensure_placeholder()
		return false
	for item: Variant in items:
		if typeof(item) != TYPE_DICTIONARY:
			continue
		var id := str(item.get("id", item.get("decor_id", "")))
		if id.is_empty():
			load_warning.emit("skipping entry without id")
			continue
		if not _validate_entry(item):
			load_warning.emit("invalid entry: %s" % id)
			continue
		_entries[id] = item.duplicate(true)
	_ensure_placeholder()
	_valid = not _entries.is_empty()
	return _valid


func load_from_json_file(path: String) -> bool:
	if not FileAccess.file_exists(path):
		load_warning.emit("file not found: %s" % path)
		_ensure_placeholder()
		return false
	var raw := FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(raw)
	if typeof(parsed) != TYPE_DICTIONARY:
		load_warning.emit("invalid json catalog")
		_ensure_placeholder()
		return false
	return load_from_dictionary(parsed)


func has_decor(decor_id: String) -> bool:
	return _entries.has(decor_id)


func get_decor(decor_id: String) -> Dictionary:
	if _entries.has(decor_id):
		return _entries[decor_id].duplicate(true)
	return _entries[PLACEHOLDER_ID].duplicate(true)


func resolve_scene_path(decor_id: String) -> String:
	var entry := get_decor(decor_id)
	return str(entry.get("path", entry.get("mesh", "placeholder")))


func entry_count() -> int:
	return _entries.size()


func is_valid() -> bool:
	return _valid


func all_ids() -> Array[String]:
	var ids: Array[String] = []
	for k: Variant in _entries.keys():
		ids.append(str(k))
	ids.sort()
	return ids


func _validate_entry(item: Dictionary) -> bool:
	var id := str(item.get("id", item.get("decor_id", "")))
	return not id.is_empty()


func _ensure_placeholder() -> void:
	if _entries.has(PLACEHOLDER_ID):
		return
	_entries[PLACEHOLDER_ID] = {
		"id": PLACEHOLDER_ID,
		"path": "res://decor/placeholder.tscn",
		"mesh": "placeholder",
		"material_token": "fog",
		"fallback": true,
	}
