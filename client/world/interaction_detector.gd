class_name InteractionDetector
extends RefCounted

signal prompt_changed(prompt: Dictionary)

var _targets: Dictionary = {}
var _active_prompt: Dictionary = {}


func clear() -> void:
	_targets.clear()
	if not _active_prompt.is_empty():
		_active_prompt = {}
		prompt_changed.emit(_active_prompt)


func register_target(id: String, pos: Vector3, label: String, radius: float = 2.0) -> void:
	if id.is_empty() or radius <= 0.0:
		return
	_targets[id] = {
		"id": id,
		"position": pos,
		"label": label,
		"radius": radius,
	}


func unregister_target(id: String) -> void:
	_targets.erase(id)
	if _active_prompt.get("id", "") == id:
		_active_prompt = {}
		prompt_changed.emit(_active_prompt)


func has_prompt() -> bool:
	return not _active_prompt.is_empty()


func get_prompt() -> Dictionary:
	return _active_prompt


func update_focus(actor_position: Vector3) -> Dictionary:
	var best: Dictionary = {}
	var best_dist := INF
	var ids: Array = _targets.keys()
	ids.sort()
	for id: String in ids:
		var target: Dictionary = _targets[id]
		var dist := actor_position.distance_to(target["position"])
		if dist <= float(target["radius"]) and dist < best_dist:
			best_dist = dist
			best = {
				"id": id,
				"label": str(target["label"]),
				"distance": dist,
			}

	if best.get("id", "") != _active_prompt.get("id", "") or best.get("label", "") != _active_prompt.get("label", ""):
		_active_prompt = best
		prompt_changed.emit(_active_prompt)
	else:
		_active_prompt = best
	return _active_prompt
