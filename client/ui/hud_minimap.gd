class_name HudMinimap
extends PanelContainer

signal ping_requested(world_x: float, world_y: float)
signal room_clicked(room_id: String)

const FUNCTION_TOKENS: Dictionary = {
	"office": &"steel_500",
	"it": &"blue_team",
	"security": &"warn",
	"server": &"ok",
	"corridor": &"steel_700",
	"meeting": &"fog",
	"outdoor": &"steel_900",
}

const STATE_TOKENS: Dictionary = {
	"up": &"ok",
	"down": &"alarm",
	"degraded": &"warn",
	"unknown": &"fog",
}

var accent := &"blue_team"
var _palette: Theme
var _ui_theme: Theme
var _canvas: Control
var _rooms: Array[Dictionary] = []
var _devices: Array[Dictionary] = []
var _objective_edge: Vector2 = Vector2.ZERO
var _has_objective: bool = false
var _player := Vector2.INF
var _map_size: Vector2 = Vector2(160.0, 120.0)


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_STOP
	custom_minimum_size = _map_size
	if _ui_theme != null:
		theme = _ui_theme
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	if _ui_theme != null:
		theme = _ui_theme
	_apply_panel_style()
	_canvas.queue_redraw()


func set_player(point: Vector2) -> void:
	_player = point
	_canvas.queue_redraw()


func set_rooms(rooms: Array[Dictionary]) -> void:
	_rooms = rooms.duplicate(true)
	_canvas.queue_redraw()


func set_devices(devices: Array[Dictionary]) -> void:
	_devices = devices.duplicate(true)
	_canvas.queue_redraw()


func set_objective_edge(dir: Vector2) -> void:
	if dir.length_squared() < 0.0001:
		_has_objective = false
		_objective_edge = Vector2.ZERO
	else:
		_has_objective = true
		_objective_edge = dir.normalized()
	_canvas.queue_redraw()


func clear_objective() -> void:
	_has_objective = false
	_objective_edge = Vector2.ZERO
	_canvas.queue_redraw()


func room_count() -> int:
	return _rooms.size()


func device_count() -> int:
	return _devices.size()


func has_objective_arrow() -> bool:
	return _has_objective


func _build() -> void:
	_apply_panel_style()
	_canvas = Control.new()
	_canvas.name = "Canvas"
	_canvas.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_on_canvas_draw)
	add_child(_canvas)
	gui_input.connect(_on_gui_input)


func _apply_panel_style() -> void:
	if _palette == null:
		return
	var box := StyleBoxFlat.new()
	box.bg_color = _palette.get_color(&"ink", &"Palette")
	box.border_color = _palette.get_color(&"steel_500", &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(4)
	add_theme_stylebox_override(&"panel", box)


func _on_canvas_draw() -> void:
	if _palette == null:
		return
	var size := _canvas.size
	if size.x < 1.0 or size.y < 1.0:
		return

	for room: Dictionary in _rooms:
		var rect: Rect2 = room.get("rect", Rect2())
		var function_name: String = str(room.get("function", "office")).to_lower()
		var token: StringName = FUNCTION_TOKENS.get(function_name, &"steel_500")
		var col: Color = _palette.get_color(token, &"Palette")
		col.a = 0.55
		_canvas.draw_rect(rect, col, true)

	for device: Dictionary in _devices:
		var pos: Vector2 = device.get("pos", Vector2.ZERO)
		var state_name: String = str(device.get("state", "unknown")).to_lower()
		var token: StringName = STATE_TOKENS.get(state_name, &"fog")
		var col: Color = _palette.get_color(token, &"Palette")
		if state_name == "lift":
			_canvas.draw_rect(Rect2(pos-Vector2(5,5), Vector2(10,10)), _palette.get_color(&"warn", &"Palette"), false, 2)
		else:
			_canvas.draw_circle(pos, 3.0, col)

	if _player.is_finite():
		_canvas.draw_arc(_player, 6, 0, TAU, 20, _palette.get_color(&"text", &"Palette"), 2, true)
		_canvas.draw_circle(_player, 3, _palette.get_color(accent, &"Palette"))

	if _has_objective:
		var center := size * 0.5
		var edge_pt := center + _objective_edge * (minf(size.x, size.y) * 0.42)
		var arrow_col: Color = _palette.get_color(accent, &"Palette")
		_canvas.draw_line(center, edge_pt, arrow_col, 2.0, true)
		_canvas.draw_circle(edge_pt, 4.0, arrow_col)


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			var local := mb.position
			ping_requested.emit(local.x, local.y)
			for room: Dictionary in _rooms:
				var rect: Rect2 = room.get("rect", Rect2())
				if rect.has_point(local):
					room_clicked.emit(str(room.get("id", "")))
					break
