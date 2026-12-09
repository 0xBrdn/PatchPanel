class_name InteractionPrompt
extends HBoxContainer

signal hold_completed
signal cancelled

var _palette: Theme
var _ui_theme: Theme
var _glyph_label: Label
var _verb_label: Label
var _hold_ring: Control
var _hold_progress: float = 0.0
var _holding: bool = false
var _action_name: StringName = &""
var _verb_text: String = ""


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	alignment = BoxContainer.ALIGNMENT_CENTER
	add_theme_constant_override(&"separation", 10)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_apply_colors()


func set_prompt(action: StringName, verb: String, glyph_text: String = "") -> void:
	_action_name = action
	_verb_text = verb
	_verb_label.text = verb
	if glyph_text.is_empty():
		_glyph_label.text = str(action).to_upper()
	else:
		_glyph_label.text = glyph_text
	_hold_progress = 0.0
	_holding = false
	_update_ring()
	visible = true


func clear_prompt() -> void:
	_action_name = &""
	_verb_text = ""
	_verb_label.text = ""
	_glyph_label.text = ""
	_hold_progress = 0.0
	_holding = false
	_update_ring()
	visible = false
	cancelled.emit()


func get_action() -> StringName:
	return _action_name


func get_verb() -> String:
	return _verb_text


func set_hold_progress(ratio: float) -> void:
	_hold_progress = clampf(ratio, 0.0, 1.0)
	_holding = _hold_progress > 0.0 and _hold_progress < 1.0
	_update_ring()
	if _hold_progress >= 1.0:
		hold_completed.emit()


func get_hold_progress() -> float:
	return _hold_progress


func is_holding() -> bool:
	return _holding


func _build() -> void:
	var glyph_panel := PanelContainer.new()
	glyph_panel.name = "GlyphPanel"
	glyph_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _ui_theme != null:
		glyph_panel.theme = _ui_theme

	var box := StyleBoxFlat.new()
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(6)
	glyph_panel.add_theme_stylebox_override(&"panel", box)
	glyph_panel.set_meta("style", box)

	_glyph_label = Label.new()
	_glyph_label.name = "Glyph"
	_glyph_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_glyph_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	glyph_panel.add_child(_glyph_label)
	add_child(glyph_panel)

	_verb_label = Label.new()
	_verb_label.name = "Verb"
	_verb_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_verb_label)

	_hold_ring = _HoldRing.new()
	_hold_ring.name = "HoldRing"
	_hold_ring.custom_minimum_size = Vector2(28.0, 28.0)
	_hold_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hold_ring)

	_apply_colors()
	visible = false


func _apply_colors() -> void:
	if _palette == null:
		return
	var text_col := _palette.get_color(&"text", &"Palette")
	var steel_900 := _palette.get_color(&"steel_900", &"Palette")
	var steel_500 := _palette.get_color(&"steel_500", &"Palette")
	var blue := _palette.get_color(&"blue_team", &"Palette")

	_glyph_label.add_theme_color_override(&"font_color", text_col)
	_verb_label.add_theme_color_override(&"font_color", text_col)

	var glyph_panel: PanelContainer = get_node("GlyphPanel")
	var box: StyleBoxFlat = glyph_panel.get_meta("style")
	box.bg_color = steel_900
	box.border_color = steel_500
	glyph_panel.add_theme_stylebox_override(&"panel", box)

	if _hold_ring is _HoldRing:
		(_hold_ring as _HoldRing).set_colors(steel_500, blue)


func _update_ring() -> void:
	if _hold_ring is _HoldRing:
		(_hold_ring as _HoldRing).progress = _hold_progress
		_hold_ring.visible = _hold_progress > 0.0
		_hold_ring.queue_redraw()


class _HoldRing:
	extends Control

	var progress: float = 0.0
	var track_color: Color
	var fill_color: Color
	var _colors_ready: bool = false

	func set_colors(track: Color, fill: Color) -> void:
		track_color = track
		fill_color = fill
		_colors_ready = true
		queue_redraw()

	func _draw() -> void:
		if not _colors_ready:
			return
		var center := size * 0.5
		var radius := minf(size.x, size.y) * 0.4
		draw_arc(center, radius, 0.0, TAU, 28, track_color, 2.5, true)
		if progress > 0.0:
			draw_arc(
				center,
				radius,
				-PI * 0.5,
				-PI * 0.5 + TAU * progress,
				28,
				fill_color,
				2.5,
				true
			)
