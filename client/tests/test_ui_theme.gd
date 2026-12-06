extends SceneTree

const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	assert(ui_theme.default_font_size == 16)
	var panel_sb := ui_theme.get_stylebox(&"panel", &"PanelContainer") as StyleBoxFlat
	assert(panel_sb != null)
	assert(panel_sb.bg_color.is_equal_approx(palette.get_color(&"ink", &"Palette")))
	assert(panel_sb.border_color.is_equal_approx(palette.get_color(&"steel_500", &"Palette")))
	assert(panel_sb.border_width_left == 1)

	var btn_focus := ui_theme.get_stylebox(&"focus", &"Button") as StyleBoxFlat
	assert(btn_focus != null)
	assert(btn_focus.border_color.is_equal_approx(palette.get_color(&"blue_team", &"Palette")))
	assert(ui_theme.get_color(&"font_color", &"Label").is_equal_approx(palette.get_color(&"text", &"Palette")))

	quit(0)
