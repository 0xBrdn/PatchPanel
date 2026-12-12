extends SceneTree
## Directional light rig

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
	var dirs := lights.filter(func(l): return l is DirectionalLight3D)
	passed = passed and dirs.size() >= 2
	var rim_ok := false
	for l in dirs:
		if l.light_color.is_equal_approx(palette.get_color(&"blue_team", &"Palette")):
			rim_ok = true
	passed = passed and rim_ok
	if not passed:
		push_error("Directional light rig check failed")
	quit(0 if passed else 1)
