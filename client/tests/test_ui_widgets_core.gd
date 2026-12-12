extends SceneTree

const UiTheme := preload("res://ui/ui_theme.gd")
const UiWidgetsCore := preload("res://ui/widgets_core.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var btn := UiWidgetsCore.make_button("Connect", ui_theme)
	assert(btn.text == "Connect" and btn.focus_mode == Control.FOCUS_ALL)

	var panel := UiWidgetsCore.make_panel("Terminal", ui_theme)
	assert(panel.get_node("Body/Title").text == "Terminal")

	var tabs := UiWidgetsCore.make_tabs(["Console", "Ports"], ui_theme)
	assert(tabs.get_tab_count() == 2 and tabs.get_tab_title(1) == "Ports")

	var toggle := UiWidgetsCore.make_toggle("Reduced Motion", true, ui_theme)
	assert(toggle.button_pressed and toggle.focus_mode == Control.FOCUS_ALL)

	var slider := UiWidgetsCore.make_slider(80.0, 150.0, 100.0, ui_theme)
	assert(slider.min_value == 80.0 and slider.max_value == 150.0 and slider.value == 100.0)

	for fixture: Node in [btn, panel, tabs, toggle, slider]:
		fixture.free()
	quit(0)
