class_name StateStore
extends RefCounted

signal snapshot_applied(seq: int)
signal diff_applied(seq: int, changed_count: int, removed_count: int)
signal entity_updated(kind: String, id: String, fields: Dictionary)
signal entity_removed(kind: String, id: String)

var last_seq: int = -1
var _entities: Dictionary = {}


func clear() -> void:
	_entities.clear()
	last_seq = -1


func count() -> int:
	return _entities.size()


func has_entity(kind: String, id: String) -> bool:
	return _entities.has(_key(kind, id))


func get_entity(kind: String, id: String) -> Dictionary:
	return _entities.get(_key(kind, id), {})


func get_fields(kind: String, id: String) -> Dictionary:
	var entity: Dictionary = _entities.get(_key(kind, id), {})
	return entity.get("fields", {})


func entities_of_kind(kind: String) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for entity: Dictionary in _entities.values():
		if entity.get("kind", "") == kind:
			result.append(entity)
	return result


func apply_message(message: Dictionary) -> bool:
	var msg_type: String = str(message.get("type", ""))
	if msg_type == "snapshot":
		return apply_snapshot(message)
	if msg_type == "diff":
		return apply_diff(message)
	return false


func apply_snapshot(snapshot: Dictionary) -> bool:
	if int(snapshot.get("schema_version", 0)) != 1:
		return false
	var seq: int = int(snapshot.get("seq", -1))
	if seq < 0:
		return false

	_entities.clear()
	var entities: Array = snapshot.get("entities", [])
	for raw: Variant in entities:
		if typeof(raw) != TYPE_DICTIONARY:
			continue
		var entry: Dictionary = raw
		var kind: String = str(entry.get("kind", ""))
		var id: String = str(entry.get("id", ""))
		if kind.is_empty() or id.is_empty():
			continue
		var fields: Dictionary = entry.get("fields", {}).duplicate(true)
		_entities[_key(kind, id)] = {"kind": kind, "id": id, "fields": fields}

	last_seq = seq
	snapshot_applied.emit(seq)
	return true


func apply_diff(diff: Dictionary) -> bool:
	if int(diff.get("schema_version", 0)) != 1:
		return false
	var seq: int = int(diff.get("seq", -1))
	if seq <= last_seq:
		return false

	var removed_count := 0
	for raw_ref: Variant in diff.get("removed", []):
		if typeof(raw_ref) != TYPE_DICTIONARY:
			continue
		var ref: Dictionary = raw_ref
		var kind: String = str(ref.get("kind", ""))
		var id: String = str(ref.get("id", ""))
		var k := _key(kind, id)
		if _entities.erase(k):
			removed_count += 1
			entity_removed.emit(kind, id)

	var changed_count := 0
	for raw_ent: Variant in diff.get("changed", []):
		if typeof(raw_ent) != TYPE_DICTIONARY:
			continue
		var entry: Dictionary = raw_ent
		var kind: String = str(entry.get("kind", ""))
		var id: String = str(entry.get("id", ""))
		if kind.is_empty() or id.is_empty():
			continue
		var fields: Dictionary = entry.get("fields", {}).duplicate(true)
		_entities[_key(kind, id)] = {"kind": kind, "id": id, "fields": fields}
		changed_count += 1
		entity_updated.emit(kind, id, fields)

	last_seq = seq
	diff_applied.emit(seq, changed_count, removed_count)
	return true


static func _key(kind: String, id: String) -> String:
	return "%s:%s" % [kind, id]
