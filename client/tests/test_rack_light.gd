extends SceneTree

const MAIN := preload("res://scenes/main.tscn")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var light := scene.get_node("RackLight") as OmniLight3D
	var passed := light != null and light.bloom_enabled
	passed = passed and light.color.is_equal_approx(Color(1.0, 0.6, 0.2, 1.0))
	passed = passed and light.light_energy == 2.5
	passed = passed and light.light_indirect_energy == 0.4
	passed = passed and not light.shadow_enabled
	passed = passed and light.range == 16.0
	if not passed:
		push_error("Rack light configuration check failed")
	quit(0 if passed else 1)