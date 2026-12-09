extends SceneTree

const PatchBayMenu := preload("res://menu/patch_bay_menu.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var menu := PatchBayMenu.new(palette, ui_theme)
	root.add_child(menu)

	assert(menu.get_jack_glow_token(&"continue") == &"blue_team")
	assert(menu.get_jack_glow_token(&"missions") == &"steel_500")

	menu.set_jack_hovered(&"missions", true)
	assert(menu.is_jack_hovered(&"missions"))
	assert(menu.get_jack_glow_token(&"missions") == &"blue_team")
	menu.set_jack_hovered(&"missions", false)

	var down := InputEventKey.new()
	down.keycode = KEY_DOWN
	down.pressed = true
	assert(menu.handle_nav_event(down))
	assert(menu.get_focused_id() == &"missions")

	var joy := InputEventJoypadButton.new()
	joy.button_index = JOY_BUTTON_DPAD_DOWN
	joy.pressed = true
	assert(menu.handle_nav_event(joy))
	assert(menu.get_focused_id() == &"sandbox")

	var src := FileAccess.get_file_as_string("res://menu/patch_bay_menu.gd")
	assert(src.find("Color(") == -1)

	quit(0)
