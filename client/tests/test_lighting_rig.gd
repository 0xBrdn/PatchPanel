extends SceneTree
## Lighting rig

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func _collect(node: Node, out: Array) -> void:
	for child in node.get_children():
		if child is Light3D:
			out.append(child)
		_collect(child, out)


func run() -> void:
	var scene := Office.spawn(root)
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
