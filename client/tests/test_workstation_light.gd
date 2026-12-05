extends SceneTree

const MAIN := preload("res://scenes/main.tscn")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var light := scene.get_node("WorkstationLight") as OmniLight3D
	var passed := light != null and light.bloom_enabled
	passed = passed and light.color.is_equal_approx(Color(0.4, 0.8, 0.6, 1.0))
	passed = passed and light.light_energy == 2.0
	passed = passed and light.light_indirect_energy == 0.3
	passed = passed and not light.shadow_enabled
	passed = passed and light.range == 14.0
	if not passed:
		push_error("Workstation light configuration check failed")
	quit(0 if passed else 1)