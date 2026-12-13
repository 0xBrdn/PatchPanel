extends SceneTree

const MenuFlow := preload("res://menu/menu_flow.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var flow := MenuFlow.new(palette, ui_theme)
	root.add_child(flow)

	var backs: Array[String] = []
	flow.back_navigated.connect(func(screen: String) -> void:
		backs.append(screen)
	)

	flow.start_boot()
	assert(flow.current_screen() == "splash")
	var boot := flow.get_node("BootSplash") as PanelContainer
	assert(boot.is_running())
	assert(boot.get_theme_stylebox("panel").bg_color == ProjectSettings.get_setting("application/boot_splash/bg_color"))
	assert(boot.find_child("Title", true, false).material is ShaderMaterial)

	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	assert(flow.handle_back_event(esc))
	assert(backs.has("splash"))

	flow.open_settings()
	assert(flow.current_screen() == "settings")
	assert(flow.get_node("Settings").visible)
	var bkey := InputEventKey.new()
	bkey.keycode = KEY_B
	bkey.pressed = true
	assert(flow.handle_back_event(bkey))
	assert(backs.has("settings"))
	assert(not flow.get_node("Settings").visible)

	flow.open_debrief({"score": 10, "objectives": [], "events": []})
	assert(flow.current_screen() == "debrief")
	var joy := InputEventJoypadButton.new()
	joy.button_index = JOY_BUTTON_B
	joy.pressed = true
	assert(flow.handle_back_event(joy))
	assert(backs.has("debrief"))

	var src := FileAccess.get_file_as_string("res://menu/menu_flow.gd")
	assert(src.find("Color(") == -1)
	assert(FileAccess.get_file_as_string("res://menu/boot_splash.gd").find("Color(") == -1)

	quit(0)
