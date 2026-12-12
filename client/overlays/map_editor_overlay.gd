class_name MapEditorOverlay
extends CanvasLayer

const FloorView := preload("res://world/floor_view.gd")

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
var _board: Control
var _wire_start := ""
var _drafts := {}
var _level := 0
const CELL := 30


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


func switch_floor(view: FloorView, preserve: bool) -> void:
	# Keep edits on the old level when riding back and forth during an editor session.
	if preserve:
		_drafts[_level] = [_rooms, _props, _ports, _cables]
	else:
		_drafts.clear()
	_level = view.level
	_wire_start = ""
	_selected = ""
	if _drafts.has(_level):
		var draft: Array = _drafts[_level]
		_rooms = draft[0]
		_props = draft[1]
		_ports = draft[2]
		_cables = draft[3]
		_refresh_list()
	else:
		load_layout(view)


func load_layout(store) -> void:
	_rooms = []
	_props = []
	_ports = []
	_cables = []
	_selected = ""
	for entry: Dictionary in store.entities_of_kind("room"):
		var bounds: Array = entry.fields.get("bounds", [])
		if bounds.size() == 4:
			_rooms.append({"id":entry.id, "cell":bounds.slice(0, 2), "extent":bounds.slice(2)})
	for entry: Dictionary in store.entities_of_kind("device"):
		if entry.fields.has("position"):
			_props.append({"id":entry.id, "cell":entry.fields.position})
	for entry: Dictionary in store.entities_of_kind("port"):
		_ports.append({"id":entry.id, "owner":entry.fields.owner_id})
		if entry.fields.get("port_kind") == "wall_jack" and entry.fields.has("position"):
			_props.append({"id":entry.id, "cell":entry.fields.position})
	for entry: Dictionary in store.entities_of_kind("cable"):
		var ends: Array = entry.fields.endpoints
		if ends.size() == 2:
			var renderer := preload("res://cables/cable_renderer.gd")
			_cables.append({"id":entry.id, "a":renderer._endpoint_key(ends[0]), "b":renderer._endpoint_key(ends[1])})
	_refresh_list()


func set_status(text: String) -> void:
	_status.text = text


func _draw_board() -> void:
	if not _palette:
		return
	var edge := _palette.get_color(&"line", &"Palette")
	for axis in 2:
		var step := Vector2.RIGHT if axis == 0 else Vector2.DOWN
		var along := Vector2(0, _board.size.y) if axis == 0 else Vector2(_board.size.x, 0)
		for i in ceili(_board.size[axis] / CELL):
			_board.draw_line(step*i*CELL, step*i*CELL+along, edge, 1)
	for entry in _rooms + _props:
		var pos := Vector2(entry.cell[0], entry.cell[1])*CELL
		var extent: Array = entry.get("extent", [1,1])
		var col := _palette.get_color(&"ok" if entry.id == _selected else &"accent", &"Palette")
		var rect := Rect2(pos, Vector2(extent[0],extent[1])*CELL)
		if entry.has("extent"):
			_board.draw_rect(rect, col, false, 2)
		else:
			_board.draw_rect(rect, col)
		_board.draw_string(ThemeDB.fallback_font, pos+Vector2(3,-4), str(entry.id), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, col)


func _place(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		return
	var cell := Vector2i(event.position / CELL)
	match _tool:
		"room":
			place_room("room-%d" % (_rooms.size()+1),cell)
		"prop":
			place_prop("prop-%d" % (_props.size()+1),cell)
		"port":
			for item: Dictionary in _props:
				if item.cell == [cell.x,cell.y]:
					place_port("port-%d" % (_ports.size()+1),item.id)
					return
			set_status("Click an equipment cell to add a port")
		"select":
			for item in _props + _rooms:
				if item.id == _selected:
					item.cell = [cell.x,cell.y]
					_refresh_list()
					return
			set_status("Pick a room or equipment row, then click its new cell")
		"cable":
			set_status("Select two ports in the list to connect them")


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
	_rooms.append({"id": room_id, "cell": [cell.x, cell.y], "extent": [4, 4]})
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
		var extent: Array = r.get("extent", [4, 4])
		lines.append("    extent: [%s, %s]" % [str(extent[0]), str(extent[1])])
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
	_status.text = "Exported"
	exported.emit(text)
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
	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(body)
	_board = Control.new()
	_board.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_board.clip_contents = true
	_board.draw.connect(_draw_board)
	_board.gui_input.connect(_place)
	body.add_child(_board)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size.x = 385
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	_list = VBoxContainer.new()
	scroll.add_child(_list)
	var hint := Label.new()
	hint.text = "Tab   Tool     Click   Place on grid     Select   Pick a row then move it     Cable   Pick two ports     E   Export layout     %s   Close" % preload("res://input/input_layer.gd").shortcut("terminal_close")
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
	_board.queue_redraw()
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
	var row := Button.new()
	row.focus_mode = Control.FOCUS_NONE
	row.pressed.connect(func() -> void:
		_selected = id
		if _tool == "cable" and kind == "port":
			if _wire_start.is_empty():
				_wire_start = id
				set_status("Connect " + id + " to a second port")
			elif _wire_start != id:
				wire_cable("lead-%d" % (_cables.size()+1), _wire_start, id)
				_wire_start = ""
				set_status("Connected")
				return
		_refresh_list()
	)
	row.text = "%s: %s%s" % [kind, id, " *" if id == _selected else ""]
	if _palette:
		row.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_list.add_child(row)
