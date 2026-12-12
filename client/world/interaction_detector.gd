class_name InteractionDetector
extends RefCounted

signal prompt_changed(prompt: Dictionary)

var _targets: Dictionary = {}
var _active_prompt: Dictionary = {}
var _last_position := Vector3.INF


func clear() -> void:
	_last_position = Vector3.INF
	_targets.clear()
	if not _active_prompt.is_empty():
		_active_prompt = {}
		prompt_changed.emit(_active_prompt)


func register_target(id: String, pos: Vector3, label: String, radius: float = 2.0) -> void:
	if id.is_empty() or radius <= 0.0:
		return
	_last_position = Vector3.INF
	_targets[id] = {
		"id": id,
		"position": pos,
		"label": label,
		"radius_sq": radius * radius,
	}


func unregister_target(id: String) -> void:
	_last_position = Vector3.INF
	_targets.erase(id)
	if _active_prompt.get("id", "") == id:
		_active_prompt = {}
		prompt_changed.emit(_active_prompt)


func has_prompt() -> bool:
	return not _active_prompt.is_empty()


func get_prompt() -> Dictionary:
	return _active_prompt


func update_focus(actor_position: Vector3) -> Dictionary:
	if _last_position == actor_position:
		return _active_prompt
	_last_position = actor_position
	var nearest := ""
	var best_sq := INF
	for id: String in _targets:
		var target: Dictionary = _targets[id]
		var distance_sq := actor_position.distance_squared_to(target.position)
		if distance_sq > target.radius_sq:
			continue
		if distance_sq < best_sq or (distance_sq == best_sq and id < nearest):
			nearest = id
			best_sq = distance_sq
	var label := "" if nearest.is_empty() else str(_targets[nearest].label)
	if nearest != _active_prompt.get("id", "") or label != _active_prompt.get("label", ""):
		_active_prompt = {} if nearest.is_empty() else {"id":nearest, "label":label, "distance":sqrt(best_sq)}
		prompt_changed.emit(_active_prompt)
	elif not nearest.is_empty():
		_active_prompt.distance = sqrt(best_sq)
	return _active_prompt
