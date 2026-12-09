extends SceneTree

const CaptionService := preload("res://accessibility/caption_service.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	palette.set_color(&"ink", &"Palette", Color(0.9, 0.9, 0.9, 1.0))
	var captions := CaptionService.new(palette)
	root.add_child(captions)
	var seen: Array = []
	captions.caption_shown.connect(func(t): seen.append(t))
	captions.show_cue("badge_beep_ok")
	assert(seen.is_empty())
	captions.set_enabled(true)
	captions.show_cue("badge_beep_ok")
	assert(seen.size() == 1)
	assert(str(seen[0]).find("Badge") != -1)
	captions.show_cue("rj45_click_in")
	captions.show_text("Custom cue")
	assert(captions.is_enabled())
	var src := FileAccess.get_file_as_string("res://accessibility/caption_service.gd")
	assert(src.find("Color(0.") == -1)
	print("test_caption_service OK")
	quit(0)
