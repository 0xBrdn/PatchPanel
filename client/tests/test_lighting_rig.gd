extends SceneTree
## Lighting rig
## The M31 spike used hardcoded lights; V3 (§4.3, §13.3) builds the rig from palette
## tokens through LightBudget, so this checks that current rig.

const MAIN := preload("res://scenes/main.tscn")


func _initialize() -> void:
	call_deferred("run")


func _collect(node: Node, out: Array) -> void:
	for child in node.get_children():
		if child is Light3D:
			out.append(child)
		_collect(child, out)


func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var palette: Theme = root.get_node("Palette").theme
	var lights: Array = []
	_collect(scene, lights)
	var passed := true
	passed = passed and lights.size() >= 4
	passed = passed and lights.size() <= 32
	var dirs := lights.filter(func(l): return l is DirectionalLight3D)
	var omnis := lights.filter(func(l): return l is OmniLight3D)
	passed = passed and dirs.size() >= 2 and omnis.size() >= 2
	for l in omnis:
		passed = passed and not l.shadow_enabled
	if not passed:
		push_error("Lighting rig check failed")
	quit(0 if passed else 1)
