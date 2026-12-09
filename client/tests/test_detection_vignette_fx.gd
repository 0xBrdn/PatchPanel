extends SceneTree

const DetectionVignetteFx := preload("res://fx/detection_vignette_fx.gd")
const FxService := preload("res://fx/fx_service.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = Theme.new()
	palette.set_color(&"void", &"Palette", Color(0.03, 0.035, 0.05, 1.0))
	palette.set_color(&"warn", &"Palette", Color(1.0, 0.69, 0.125, 1.0))
	palette.set_color(&"alarm", &"Palette", Color(1.0, 0.23, 0.3, 1.0))

	var fx := DetectionVignetteFx.new(palette)
	root.add_child(fx)

	assert(fx.get_grade() == "normal")
	assert(fx.get_music_state() == "normal")
	assert(fx.get_intensity() == 0.0)

	fx.on_detection_level_changed({"tier": "elevated"})
	assert(fx.get_grade() == "tension")
	assert(fx.get_music_state() == "tension")

	fx.on_detection_level_changed({"tier": "lockdown"})
	assert(fx.get_grade() == "critical")
	assert(fx.get_music_state() == "critical")
	assert(fx.is_strobing_enabled())

	fx.set_accessibility(false, true)
	assert(not fx.is_strobing_enabled())

	fx.on_detection_level_changed({"tier": "normal"})
	assert(fx.get_grade() == "normal")
	assert(fx.get_music_state() == "normal")

	var src := FileAccess.get_file_as_string("res://fx/detection_vignette_fx.gd")
	assert(src.find("Color(0.") == -1)
	assert(src.find("Color(1.") == -1)

	var service := FxService.new(palette)
	root.add_child(service)
	service.handle_event("DetectionLevelChanged", {"tier": "elevated"})
	assert(service.get_detection_grade() == "tension")
	assert(service.get_music_state() == "tension")
	service.set_accessibility(true, true)
	service.handle_event("DetectionLevelChanged", {"tier": "lockdown"})
	assert(service.get_detection_grade() == "critical")
	assert(not service.detection.is_strobing_enabled())

	print("test_detection_vignette_fx OK")
	quit(0)
