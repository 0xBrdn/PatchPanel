extends SceneTree

const FootstepFx := preload("res://fx/footstep_fx.gd")
const FxService := preload("res://fx/fx_service.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var fx := FootstepFx.new(palette)
	root.add_child(fx)
	var surfaces: Array[String] = []
	fx.footstep_played.connect(func(s: String) -> void:
		surfaces.append(s)
	)
	fx.on_footstep({"surface": "tile", "x": 10, "y": 5})
	assert(fx.get_last_surface() == "tile")
	assert(fx.play_count() == 1)
	assert(surfaces == ["tile"])
	fx.set_accessibility(true, false)
	fx.on_footstep({"surface": "carpet"})
	assert(fx.play_count() == 2)

	var svc := FxService.new(palette)
	root.add_child(svc)
	svc.handle_event("FootstepEmitted", {"surface": "metal"})
	assert(svc.footsteps.get_last_surface() == "metal")

	var src := FileAccess.get_file_as_string("res://fx/footstep_fx.gd")
	assert(src.find("Color(") == -1)

	quit(0)
