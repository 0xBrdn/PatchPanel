class_name MapEditorOverlay
extends CanvasLayer

signal exported(yaml_text: String)
signal validation_failed(reason: String)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _tool: String = "room"
var _rooms: Array = []
var _props: Array = []
var _ports: Array = []
var _cables: Array = []
var _selected: String = ""
var _root: Control
var _title: Label
var _tool_label: Label
var _status: Label
var _list: VBoxContainer


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 46
	_build()
	set_visible_ui(false)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_visible_ui(show: bool) -> void:
	_visible_ui = show
	visible = show
	if _root:
		_root.visible = show


func is_open() -> bool:
	return _visible_ui


func toggle() -> void:
	set_visible_ui(not _visible_ui)


func set_tool(tool_name: String) -> void:
	if tool_name in ["room", "prop", "port", "cable", "select"]:
		_tool = tool_name
		_tool_label.text = "tool: %s" % _tool


func get_tool() -> String:
	return _tool


func cycle_tool() -> void:
	var order := ["room", "prop", "port", "cable", "select"]
	_tool = order[(order.find(_tool) + 1) % order.size()]
	_tool_label.text = "tool: %s" % _tool


func place_room(room_id: String, cell: Vector2i) -> void:
	_rooms.append({"id": room_id, "cell": [cell.x, cell.y]})
	_selected = room_id
	_refresh_list()


func place_prop(prop_id: String, cell: Vector2i) -> void:
	_props.append({"id": prop_id, "cell": [cell.x, cell.y]})
	_selected = prop_id
	_refresh_list()


func place_port(port_id: String, owner_id: String) -> void:
	_ports.append({"id": port_id, "owner": owner_id})
	_selected = port_id
	_refresh_list()


func wire_cable(cable_id: String, a: String, b: String) -> void:
	_cables.append({"id": cable_id, "a": a, "b": b})
	_selected = cable_id
	_refresh_list()


func room_count() -> int:
	return _rooms.size()


func prop_count() -> int:
	return _props.size()


func port_count() -> int:
	return _ports.size()


func cable_count() -> int:
	return _cables.size()


func validate() -> bool:
	if _rooms.is_empty():
		validation_failed.emit("map requires at least one room")
		_status.text = "invalid: no rooms"
		return false
	var port_ids: Dictionary = {}
	for p in _ports:
		port_ids[str(p.get("id", ""))] = true
	for c in _cables:
		var a := str(c.get("a", ""))
		var b := str(c.get("b", ""))
		if not port_ids.has(a) or not port_ids.has(b):
			validation_failed.emit("cable endpoints must reference ports")
			_status.text = "invalid: cable endpoints"
			return false
	_status.text = "valid"
	return true


func export_yaml() -> String:
	if not validate():
		return ""
	var lines: PackedStringArray = []
	lines.append("schema_version: 1")
	lines.append("rooms:")
	for r in _rooms:
		lines.append("  - id: %s" % str(r.get("id", "")))
		var cell = r.get("cell", [0, 0])
		lines.append("    cell: [%s, %s]" % [str(cell[0]), str(cell[1])])
	lines.append("props:")
	for p in _props:
		lines.append("  - id: %s" % str(p.get("id", "")))
		var cell = p.get("cell", [0, 0])
		lines.append("    cell: [%s, %s]" % [str(cell[0]), str(cell[1])])
	lines.append("ports:")
	for p in _ports:
		lines.append("  - id: %s" % str(p.get("id", "")))
		lines.append("    owner: %s" % str(p.get("owner", "")))
	lines.append("cables:")
	for c in _cables:
		lines.append("  - id: %s" % str(c.get("id", "")))
		lines.append("    a: %s" % str(c.get("a", "")))
		lines.append("    b: %s" % str(c.get("b", "")))
	var text := "\n".join(lines) + "\n"
	exported.emit(text)
	_status.text = "exported"
	return text


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "MapEditorRoot"
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.offset_left = 32
	_root.offset_top = 32
	_root.offset_right = -32
	_root.offset_bottom = -32
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Map Editor"
	vbox.add_child(_title)
	_tool_label = Label.new()
	_tool_label.text = "tool: room"
	vbox.add_child(_tool_label)
	_status = Label.new()
	_status.text = "ready"
	vbox.add_child(_status)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_list = VBoxContainer.new()
	scroll.add_child(_list)
	var hint := Label.new()
	hint.text = "Tab tool · E export · Esc close"
	vbox.add_child(hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var sb := StyleBoxFlat.new()
	sb.bg_color = _palette.get_color(&"panel", &"Palette")
	sb.set_content_margin_all(12)
	(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_tool_label.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))
	_status.add_theme_color_override("font_color", _palette.get_color(&"ok", &"Palette"))


func _refresh_list() -> void:
	for c in _list.get_children():
		c.queue_free()
	for r in _rooms:
		_add_row("room", str(r.get("id", "")))
	for p in _props:
		_add_row("prop", str(p.get("id", "")))
	for p in _ports:
		_add_row("port", str(p.get("id", "")))
	for c in _cables:
		_add_row("cable", str(c.get("id", "")))


func _add_row(kind: String, id: String) -> void:
	var row := Label.new()
	row.text = "%s: %s%s" % [kind, id, " *" if id == _selected else ""]
	if _palette:
		row.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_list.add_child(row)
