class_name AlertToastStack
extends VBoxContainer

signal jump_to_source(source_id: String)
signal toast_dismissed(source_id: String)

const MAX_VISIBLE := 5
const SEVERITY_TOKENS: Array[StringName] = [&"ok", &"warn", &"alarm"]

var _palette: Theme
var _ui_theme: Theme
var _entries: Array[Dictionary] = []
var _panels: Array[PanelContainer] = []


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	alignment = BoxContainer.ALIGNMENT_END
	add_theme_constant_override(&"separation", 8)


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme


func push_alert(
	title: String,
	body: String,
	severity_token: StringName,
	source_id: String = ""
) -> PanelContainer:
	var token := severity_token
	if token not in SEVERITY_TOKENS:
		token = &"warn"
	var panel := _build_toast(title, body, token, source_id)
	_entries.append({
		"title": title,
		"body": body,
		"severity": token,
		"source_id": source_id,
		"panel": panel,
	})
	_panels.append(panel)
	add_child(panel)
	_trim_to_max()
	return panel


func clear() -> void:
	for panel: PanelContainer in _panels:
		if is_instance_valid(panel):
			remove_child(panel)
			panel.queue_free()
	_panels.clear()
	_entries.clear()


func toast_count() -> int:
	return _entries.size()


func get_toast(index: int) -> Dictionary:
	if index < 0 or index >= _entries.size():
		return {}
	return _entries[index].duplicate()


func severity_of(index: int) -> StringName:
	if index < 0 or index >= _entries.size():
		return &""
	return _entries[index]["severity"]


func source_id_of(index: int) -> String:
	if index < 0 or index >= _entries.size():
		return ""
	return str(_entries[index]["source_id"])


func dismiss_at(index: int) -> void:
	if index < 0 or index >= _entries.size():
		return
	var entry: Dictionary = _entries[index]
	var panel: PanelContainer = entry["panel"]
	var sid: String = str(entry["source_id"])
	_entries.remove_at(index)
	_panels.erase(panel)
	if is_instance_valid(panel):
		remove_child(panel)
		panel.queue_free()
	toast_dismissed.emit(sid)


func _trim_to_max() -> void:
	while _entries.size() > MAX_VISIBLE:
		dismiss_at(0)


func _build_toast(
	title: String,
	body: String,
	severity_token: StringName,
	source_id: String
) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.name = "Toast_%s" % source_id if not source_id.is_empty() else "Toast"
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	if _ui_theme != null:
		panel.theme = _ui_theme

	var box := StyleBoxFlat.new()
	if _palette != null:
		box.bg_color = _palette.get_color(&"ink", &"Palette")
		box.border_color = _palette.get_color(severity_token, &"Palette")
	box.set_border_width_all(1)
	box.border_width_left = 3
	box.set_corner_radius_all(4)
	box.set_content_margin_all(10)
	panel.add_theme_stylebox_override(&"panel", box)

	var hbox := HBoxContainer.new()
	hbox.name = "Row"
	hbox.add_theme_constant_override(&"separation", 8)

	var icon := Label.new()
	icon.name = "Icon"
	icon.text = _icon_for(severity_token)
	if _palette != null:
		icon.add_theme_color_override(&"font_color", _palette.get_color(severity_token, &"Palette"))
	hbox.add_child(icon)

	var vbox := VBoxContainer.new()
	vbox.name = "Content"
	var t_lbl := Label.new()
	t_lbl.name = "Title"
	t_lbl.text = title
	if _palette != null:
		t_lbl.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
	var b_lbl := Label.new()
	b_lbl.name = "Body"
	b_lbl.text = body
	if _palette != null:
		b_lbl.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
	vbox.add_child(t_lbl)
	vbox.add_child(b_lbl)
	hbox.add_child(vbox)

	panel.add_child(hbox)

	panel.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton:
			var mb := event as InputEventMouseButton
			if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
				if not source_id.is_empty():
					jump_to_source.emit(source_id)
	)
	return panel


func _icon_for(severity_token: StringName) -> String:
	match severity_token:
		&"ok":
			return "●"
		&"alarm":
			return "⚠"
		_:
			return "▲"
