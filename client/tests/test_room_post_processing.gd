extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := Office.spawn(root)
	var environment: Environment = room.get_node("WorldEnvironment").environment
	var lut := environment.adjustment_color_correction as GradientTexture1D
	var overlay := room.get_node("WorldOverlay") as CanvasLayer
	var vignette := overlay.get_node("Vignette") as ColorRect
	var valid := environment.glow_enabled and is_zero_approx(environment.glow_bloom)
	valid = valid and environment.glow_hdr_threshold >= 1.0
	var loader = room.world_loader
	for emitter in [loader.get_device_node("SW1").get_node("StatusBar"), loader.get_device_node("desk-pc").get_node("Led")]:
		var material: StandardMaterial3D = emitter.material_override
		valid = valid and material.emission_enabled and material.emission_energy_multiplier > environment.glow_hdr_threshold
	valid = valid and environment.adjustment_enabled and lut != null
	if lut != null:
		var midtone := lut.gradient.sample(0.5)
		valid = valid and midtone.b > midtone.r
	valid = valid and overlay.layer < 0 and vignette.mouse_filter == Control.MOUSE_FILTER_IGNORE
	valid = valid and vignette.size.is_equal_approx(root.get_visible_rect().size)
	valid = valid and vignette.material is ShaderMaterial
	quit(0 if valid else 1)
