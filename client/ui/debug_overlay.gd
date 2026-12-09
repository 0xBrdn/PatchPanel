class_name DebugOverlay
extends PanelContainer

var _palette: Theme
var _ui_theme: Theme
var _frame_label: Label
var _extra_label: Label
var _visible_on: bool = false


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _ui_theme != null:
		theme = _ui_theme
	_build()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_style()


func is_overlay_visible() -> bool:
	return _visible_on


func toggle() -> bool:
	_visible_on = not _visible_on
	visible = _visible_on
	return _visible_on


func show_overlay() -> void:
	_visible_on = true
	visible = true


func hide_overlay() -> void:
	_visible_on = false
	visible = false


func set_frame_time_ms(ms: float) -> void:
	_frame_label.text = "Frame: %.1f ms" % ms


func set_extra(text: String) -> void:
	_extra_label.text = text


func get_frame_text() -> String:
	return _frame_label.text


func handle_key_event(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if key.keycode == KEY_F10:
			toggle()
			return true
	return false


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_theme_constant_override(&"separation", 4)

	_frame_label = Label.new()
	_frame_label.name = "FrameTime"
	_frame_label.text = "Frame: 0.0 ms"
	_frame_label.mouse_filter = Control.MOUSE_FILTER_IGNORE

	_extra_label = Label.new()
	_extra_label.name = "Extra"
	_extra_label.text = ""
	_extra_label.mouse_filter = Control.MOUSE_FILTER_IGNORE

	vbox.add_child(_frame_label)
	vbox.add_child(_extra_label)
	add_child(vbox)

	_apply_style()


func _apply_style() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(8)
	add_theme_stylebox_override(&"panel", box)
	_apply_text_colors()


func _apply_text_colors() -> void:
	if _palette == null:
		return
	if _frame_label == null or _extra_label == null:
		return
	var fog := _palette.get_color(&"fog", &"Palette")
	_frame_label.add_theme_color_override(&"font_color", fog)
	_extra_label.add_theme_color_override(&"font_color", fog)
