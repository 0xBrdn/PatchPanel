class_name CodexUI
extends PanelContainer

const CodexModel := preload("res://coach/codex_model.gd")

signal try_it_pressed(entry_id: String)
signal closed

var _palette: Theme
var _ui_theme: Theme
var _model: CodexModel
var _title: Label
var _lines: VBoxContainer
var _diagram: Label
var _try_btn: Button
var _current_id: String = ""


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_build()
	visible = false


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_colors()


func set_model(model: CodexModel) -> void:
	_model = model


func open_entry(entry_id: String) -> bool:
	if _model == null:
		return false
	var entry := _model.get_entry(entry_id)
	if entry.is_empty():
		return false
	if not bool(entry.get("unlocked", false)):
		return false
	_current_id = entry_id
	_title.text = str(entry.get("title", entry_id))
	for child in _lines.get_children():
		_lines.remove_child(child)
		child.queue_free()
	var explanation: Variant = entry.get("explanation", [])
	if typeof(explanation) == TYPE_ARRAY:
		var count := 0
		for line: Variant in explanation:
			if count >= 3:
				break
			var lbl := Label.new()
			lbl.text = str(line)
			if _palette != null:
				lbl.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
			_lines.add_child(lbl)
			count += 1
	_diagram.text = "Diagram: %s" % str(entry.get("diagram", "—"))
	_try_btn.visible = not str(entry.get("try_it", "")).is_empty()
	_try_btn.text = "Try it"
	visible = true
	return true


func get_current_id() -> String:
	return _current_id


func close() -> void:
	visible = false
	closed.emit()


func handle_back() -> bool:
	if not visible:
		return false
	close()
	return true


func _build() -> void:
	var vbox := VBoxContainer.new()
	vbox.name = "Body"
	vbox.add_theme_constant_override(&"separation", 8)

	_title = Label.new()
	_title.name = "Title"
	_title.text = "Codex"
	vbox.add_child(_title)

	_lines = VBoxContainer.new()
	_lines.name = "Lines"
	vbox.add_child(_lines)

	_diagram = Label.new()
	_diagram.name = "Diagram"
	_diagram.text = "Diagram: —"
	vbox.add_child(_diagram)

	_try_btn = Button.new()
	_try_btn.name = "TryIt"
	_try_btn.text = "Try it"
	_try_btn.visible = false
	_try_btn.pressed.connect(func() -> void:
		if not _current_id.is_empty():
			try_it_pressed.emit(_current_id)
	)
	if _ui_theme != null:
		_try_btn.theme = _ui_theme
	vbox.add_child(_try_btn)

	var back := Button.new()
	back.name = "Back"
	back.text = "Back"
	if _ui_theme != null:
		back.theme = _ui_theme
	back.pressed.connect(func() -> void:
		close()
	)
	vbox.add_child(back)

	add_child(vbox)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(12)
	add_theme_stylebox_override(&"panel", box)
	_title.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
	_diagram.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
