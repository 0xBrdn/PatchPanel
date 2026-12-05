extends SceneTree

const MAIN := preload("res://scenes/main.tscn")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var light := scene.get_node("WallJackLight") as OmniLight3D
	var passed := light != null and light.bloom_enabled
	passed = passed and light.color.is_equal_approx(Color(0.8, 0.4, 1.0, 1.0))
	passed = passed and light.light_energy == 1.8
	passed = passed and light.light_indirect_energy == 0.25
	passed = passed and not light.shadow_enabled
	passed = passed and light.range == 10.0
	if not passed:
		push_error("Wall jack light configuration check failed")
	quit(0 if passed else 1)