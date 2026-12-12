extends SceneTree
## Rack light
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
	var rack := scene.get_node_or_null("Props/Rack")
	passed = passed and rack != null
	var found := false
	for l in lights:
		if l is OmniLight3D and l.get_parent() == rack and l.light_color.is_equal_approx(palette.get_color(&"ok", &"Palette")):
			found = true
	passed = passed and found
	if not passed:
		push_error("Rack light check failed")
	quit(0 if passed else 1)
