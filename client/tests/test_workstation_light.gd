extends SceneTree
const MAIN := preload("res://scenes/main.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var palette: Theme = root.get_node("Palette").theme
	var anchor := scene.get_node_or_null("Props/Desk/Monitor")
	var passed: bool = anchor != null
	var found := false
	if anchor != null:
		for child in anchor.get_children():
			if child is OmniLight3D and child.light_color.is_equal_approx(palette.get_color(&"blue_team", &"Palette")) and not child.shadow_enabled:
				found = true
	passed = passed and found
	if not passed:
		push_error("Workstation light configuration check failed")
	quit(0 if passed else 1)
