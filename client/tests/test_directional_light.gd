extends SceneTree

const MAIN := preload("res://scenes/main.tscn")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	var light := scene.get_node("DirectionalLight") as DirectionalLight3D
	var passed := light != null and light.shadow_enabled
	passed = passed and light.shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL
	passed = passed and light.shadow_depth == 1024 and light.shadow_buffer_size == 2048
	passed = passed and light.color.is_equal_approx(Color(1.0, 0.98, 0.92, 1.0))
	passed = passed and light.temperature == 6500
	passed = passed and light.light_energy == 1.5
	if not passed:
		push_error("Directional light configuration check failed")
	quit(0 if passed else 1)