class_name UiWidgetsDisplay
extends RefCounted


class ProgressRing:
	extends Control

	var progress: float = 0.0:
		set(v):
			progress = clampf(v, 0.0, 1.0)
			queue_redraw()
	var track_color: Color
	var fill_color: Color

	func _init(palette: Theme) -> void:
		custom_minimum_size = Vector2(36.0, 36.0)
		track_color = palette.get_color(&"steel_500", &"Palette")
		fill_color = palette.get_color(&"blue_team", &"Palette")

	func _draw() -> void:
		var center := size * 0.5
		var radius := minf(size.x, size.y) * 0.4
		draw_arc(center, radius, 0.0, TAU, 32, track_color, 3.0, true)
		if progress > 0.0:
			draw_arc(center, radius, -PI * 0.5, -PI * 0.5 + TAU * progress, 32, fill_color, 3.0, true)


static func make_progress_ring(palette: Theme, initial: float = 0.0) -> ProgressRing:
	var ring := ProgressRing.new(palette)
	ring.progress = initial
	return ring


static func make_key_glyph(action: StringName, input_layer: Node, palette: Theme, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var box := StyleBoxFlat.new()
	box.bg_color = palette.get_color(&"steel_900", &"Palette")
	box.border_color = palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(4)
	panel.add_theme_stylebox_override(&"panel", box)

	var lbl := Label.new()
	lbl.name = "Glyph"
	lbl.text = str(input_layer.call("glyph_for_action", action))
	panel.add_child(lbl)

	if input_layer.has_signal(&"device_kind_changed"):
		input_layer.connect(&"device_kind_changed", func(_kind: int) -> void:
			lbl.text = str(input_layer.call("glyph_for_action", action))
		)
	return panel


static func make_list_row(title: String, detail: String, ui_theme: Theme) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.theme = ui_theme
	var t := Label.new()
	t.name = "Title"
	t.text = title
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var d := Label.new()
	d.name = "Detail"
	d.text = detail
	row.add_child(t)
	row.add_child(d)
	return row
