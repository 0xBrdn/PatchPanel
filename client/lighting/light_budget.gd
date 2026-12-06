extends Node

const MAX_LIGHTS := 32
const SHADOW_SOURCES := [&"player", &"guard", &"camera"]

var _lights: Array[Light3D] = []


func attach(light: Light3D, anchor: Node3D, source: StringName) -> bool:
	if light.get_parent() != null or not anchor.is_inside_tree() or _lights.size() >= MAX_LIGHTS:
		return false
	light.shadow_enabled = light.shadow_enabled and source in SHADOW_SOURCES
	_lights.append(light)
	light.tree_exiting.connect(_lights.erase.bind(light), CONNECT_ONE_SHOT)
	anchor.add_child(light)
	return true
