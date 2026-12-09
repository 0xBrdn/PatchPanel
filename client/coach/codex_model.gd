class_name CodexModel
extends RefCounted

signal entry_unlocked(entry_id: String)
signal entries_changed

const SAVE_PATH := "user://codex_unlocks.cfg"
const SAVE_SECTION := "codex"
const SAVE_KEY := "unlocked"

var _entries: Dictionary = {}
var _unlocked: Dictionary = {}


func load_from_dictionary(data: Dictionary) -> void:
	_entries.clear()
	var list: Variant = data.get("entries", [])
	if typeof(list) == TYPE_ARRAY:
		for item: Variant in list:
			if typeof(item) != TYPE_DICTIONARY:
				continue
			var id := str(item.get("id", ""))
			if id.is_empty():
				continue
			_entries[id] = item.duplicate(true)
	_load_unlocked()
	entries_changed.emit()


func load_from_json_file(path: String) -> bool:
	if not FileAccess.file_exists(path):
		return false
	var raw := FileAccess.get_file_as_string(path)
	if raw.is_empty():
		return false
	var parsed: Variant = JSON.parse_string(raw)
	if typeof(parsed) != TYPE_DICTIONARY:
		return false
	load_from_dictionary(parsed)
	return true


func entry_count() -> int:
	return _entries.size()


func unlocked_count() -> int:
	return _unlocked.size()


func has_entry(entry_id: String) -> bool:
	return _entries.has(entry_id)


func is_unlocked(entry_id: String) -> bool:
	return _unlocked.has(entry_id)


func get_entry(entry_id: String) -> Dictionary:
	if not _entries.has(entry_id):
		return {}
	var e: Dictionary = _entries[entry_id].duplicate(true)
	e["unlocked"] = is_unlocked(entry_id)
	return e


func all_entry_ids() -> Array[String]:
	var ids: Array[String] = []
	for k: Variant in _entries.keys():
		ids.append(str(k))
	ids.sort()
	return ids


func unlocked_ids() -> Array[String]:
	var ids: Array[String] = []
	for k: Variant in _unlocked.keys():
		ids.append(str(k))
	ids.sort()
	return ids


func on_concept_encountered(concept_id: String) -> bool:
	if not _entries.has(concept_id):
		return false
	if _unlocked.has(concept_id):
		return false
	_unlocked[concept_id] = true
	_persist_unlocked()
	entry_unlocked.emit(concept_id)
	entries_changed.emit()
	return true


func unlock(entry_id: String) -> bool:
	return on_concept_encountered(entry_id)


func _load_unlocked() -> void:
	_unlocked.clear()
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) != OK:
		return
	var stored: Variant = cfg.get_value(SAVE_SECTION, SAVE_KEY, [])
	if typeof(stored) == TYPE_ARRAY:
		for id: Variant in stored:
			var s := str(id)
			if not s.is_empty():
				_unlocked[s] = true


func _persist_unlocked() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SAVE_PATH)
	cfg.set_value(SAVE_SECTION, SAVE_KEY, unlocked_ids())
	cfg.save(SAVE_PATH)
