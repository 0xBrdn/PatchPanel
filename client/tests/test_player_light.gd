extends SceneTree
## Player/fill light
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
	var fill_ok := false
	for l in lights:
		if l is DirectionalLight3D and l.light_color.is_equal_approx(palette.get_color(&"fog", &"Palette")):
			fill_ok = true
	passed = passed and fill_ok
	if not passed:
		push_error("Player/fill light check failed")
	quit(0 if passed else 1)
