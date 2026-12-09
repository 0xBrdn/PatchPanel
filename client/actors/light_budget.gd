class_name LightBudget
extends RefCounted

const MAX_LIGHTS := 32
const SHADOW_ROLES := ["player", "guard", "camera"]

signal culled(active_count: int)

var _lights: Array = []


func clear() -> void:
	_lights.clear()
	culled.emit(0)


func register_light(id: String, role: String, distance: float, relevance: float = 1.0) -> void:
	_lights.append({
		"id": id,
		"role": role,
		"distance": distance,
		"relevance": relevance,
		"shadow": role in SHADOW_ROLES,
	})


func active_count() -> int:
	return min(_lights.size(), MAX_LIGHTS)


func total_registered() -> int:
	return _lights.size()


func select_active() -> Array:
	var ranked := _lights.duplicate()
	ranked.sort_custom(func(a, b):
		var sa := float(a["relevance"]) - float(a["distance"]) * 0.01
		var sb := float(b["relevance"]) - float(b["distance"]) * 0.01
		return sa > sb
	)
	var active: Array = []
	for i in ranked.size():
		if active.size() >= MAX_LIGHTS:
			break
		active.append(ranked[i])
	culled.emit(active.size())
	return active


func shadow_allowed(role: String) -> bool:
	return role in SHADOW_ROLES


func active_ids() -> Array[String]:
	var ids: Array[String] = []
	for item: Variant in select_active():
		ids.append(str(item["id"]))
	return ids
