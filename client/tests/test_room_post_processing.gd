extends SceneTree

const ROOM := preload("res://scenes/test_room.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := ROOM.instantiate()
	root.add_child(room)
	var environment: Environment = room.get_node("WorldEnvironment").environment
	var lut := environment.adjustment_color_correction as GradientTexture1D
	var overlay := room.get_node("WorldOverlay") as CanvasLayer
	var vignette := overlay.get_node("Vignette") as ColorRect
	var valid := environment.glow_enabled and is_zero_approx(environment.glow_bloom)
	valid = valid and environment.glow_hdr_threshold >= 1.0
	for path in ["Props/Desk/Monitor/Display", "Props/Rack/Blade0"]:
		var material: StandardMaterial3D = room.get_node(path).material_override
		valid = valid and material.emission_enabled and material.emission_energy_multiplier > environment.glow_hdr_threshold
	valid = valid and environment.adjustment_enabled and lut != null
	if lut != null:
		var midtone := lut.gradient.sample(0.5)
		valid = valid and midtone.b > midtone.r
	valid = valid and overlay.layer < 0 and vignette.mouse_filter == Control.MOUSE_FILTER_IGNORE
	valid = valid and vignette.size.is_equal_approx(root.get_visible_rect().size)
	valid = valid and vignette.material is ShaderMaterial
	quit(0 if valid else 1)
