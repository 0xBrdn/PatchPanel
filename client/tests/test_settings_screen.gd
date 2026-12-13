extends SceneTree

const SettingsScreen := preload("res://menu/settings_screen.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var original := ConfigFile.new()
	var had_file := original.load(SettingsScreen.SAVE_PATH) == OK
	var screen := SettingsScreen.new(palette, ui_theme)
	root.add_child(screen)

	assert(not screen.visible)
	screen.open()
	assert(screen.visible)

	var toasts: Array[String] = []
	screen.toast_requested.connect(func(msg: String) -> void:
		toasts.append(msg)
	)

	var scale := screen.set_ui_scale(1.25)
	assert(is_equal_approx(scale, 1.25))
	assert(screen.get_settings()["ui_scale"] == 1.25)
	assert(toasts.size() >= 1)

	screen.set_toggle("color_blind", true)
	assert(screen.get_settings()["color_blind"] == true)
	screen.set_toggle("reduced_flashing", true)
	screen.set_toggle("reduced_motion", true)
	screen.set_toggle("dyslexia_font", true)
	screen.set_toggle("captions", true)

	screen.set_binding("interact", "E")
	assert(screen.get_binding("interact") == "E")

	assert(screen.handle_back())
	assert(not screen.visible)

	var screen2 := SettingsScreen.new(palette, ui_theme)
	root.add_child(screen2)
	assert(is_equal_approx(float(screen2.get_settings()["ui_scale"]), 1.25))
	assert(screen2.get_settings()["color_blind"] == true)

	var src := FileAccess.get_file_as_string("res://menu/settings_screen.gd")
	assert(src.find("Color(") == -1)

	# Keep reduced motion and flashing preferences local to this test.
	if had_file:
		original.save(SettingsScreen.SAVE_PATH)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SettingsScreen.SAVE_PATH))
	quit(0)
