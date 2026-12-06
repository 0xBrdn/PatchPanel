class_name UiTheme
extends RefCounted


static func build_from_palette(palette: Theme) -> Theme:
	var theme := Theme.new()
	theme.default_font_size = 16

	var ink := palette.get_color(&"ink", &"Palette")
	var steel_900 := palette.get_color(&"steel_900", &"Palette")
	var steel_700 := palette.get_color(&"steel_700", &"Palette")
	var steel_500 := palette.get_color(&"steel_500", &"Palette")
	var fog := palette.get_color(&"fog", &"Palette")
	var text := palette.get_color(&"text", &"Palette")
	var blue := palette.get_color(&"blue_team", &"Palette")

	var panel_box := _flat_box(ink, steel_500, 1, 4, 12)
	theme.set_stylebox(&"panel", &"PanelContainer", panel_box)
	theme.set_stylebox(&"panel", &"Panel", panel_box)

	var btn_normal := _flat_box(ink, steel_500, 1, 4, 8)
	var btn_hover := _flat_box(steel_900, fog, 1, 4, 8)
	var btn_pressed := _flat_box(steel_700, blue, 1, 4, 8)
	var btn_focus := _flat_box(steel_900, blue, 2, 4, 8)
	var btn_disabled := _flat_box(ink, steel_700, 1, 4, 8)

	theme.set_stylebox(&"normal", &"Button", btn_normal)
	theme.set_stylebox(&"hover", &"Button", btn_hover)
	theme.set_stylebox(&"pressed", &"Button", btn_pressed)
	theme.set_stylebox(&"focus", &"Button", btn_focus)
	theme.set_stylebox(&"disabled", &"Button", btn_disabled)
	theme.set_color(&"font_color", &"Button", text)
	theme.set_color(&"font_hover_color", &"Button", text)
	theme.set_color(&"font_pressed_color", &"Button", blue)
	theme.set_color(&"font_focus_color", &"Button", text)
	theme.set_color(&"font_disabled_color", &"Button", fog)

	theme.set_color(&"font_color", &"Label", text)
	theme.set_color(&"font_color", &"LineEdit", text)
	theme.set_stylebox(&"normal", &"LineEdit", _flat_box(ink, steel_500, 1, 4, 8))
	theme.set_stylebox(&"focus", &"LineEdit", _flat_box(ink, blue, 2, 4, 8))

	theme.set_stylebox(&"panel", &"TabContainer", panel_box)
	theme.set_stylebox(&"tab_selected", &"TabContainer", _flat_box(steel_900, blue, 1, 4, 8))
	theme.set_stylebox(&"tab_unselected", &"TabContainer", _flat_box(ink, steel_500, 1, 4, 8))
	theme.set_color(&"font_selected_color", &"TabContainer", text)
	theme.set_color(&"font_unselected_color", &"TabContainer", fog)

	return theme


static func _flat_box(bg: Color, border: Color, border_w: int, radius: int, margin: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = bg
	box.border_color = border
	box.set_border_width_all(border_w)
	box.set_corner_radius_all(radius)
	box.set_content_margin_all(margin)
	return box
