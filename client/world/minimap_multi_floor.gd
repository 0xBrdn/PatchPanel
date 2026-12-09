class_name MinimapMultiFloor
extends Control

signal floor_changed(floor_number: int)
signal ping_requested(floor_number: int, local_pos: Vector2)

var _palette: Theme
var _layers: Dictionary = {}
var _active: int = 0
var _canvas: Node2D


func _init(palette: Theme = null) -> void:
	_palette = palette
	custom_minimum_size = Vector2(160, 120)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_canvas = Node2D.new()
	_canvas.name = "Layers"
	add_child(_canvas)
	gui_input.connect(_on_gui_input)


func configure(palette: Theme) -> void:
	_palette = palette
	_restyle()


func set_floors(floor_numbers: Array[int]) -> void:
	for child in _canvas.get_children():
		_canvas.remove_child(child)
		child.queue_free()
	_layers.clear()
	for n: int in floor_numbers:
		var layer := Node2D.new()
		layer.name = "Layer_%d" % n
		layer.visible = (n == _active)
		var room := Polygon2D.new()
		room.name = "Room"
		room.polygon = PackedVector2Array([
			Vector2(8, 8), Vector2(152, 8), Vector2(152, 112), Vector2(8, 112)
		])
		layer.add_child(room)
		_canvas.add_child(layer)
		_layers[n] = layer
	if not _layers.has(_active) and not floor_numbers.is_empty():
		_active = floor_numbers[0]
	_restyle()
	_sync_visibility()


func set_active_floor(floor_number: int) -> bool:
	if not _layers.has(floor_number):
		return false
	_active = floor_number
	_sync_visibility()
	floor_changed.emit(_active)
	return true


func get_active_floor() -> int:
	return _active


func floor_count() -> int:
	return _layers.size()


func ping_at(local_pos: Vector2) -> void:
	ping_requested.emit(_active, local_pos)


func _sync_visibility() -> void:
	for n: Variant in _layers.keys():
		var layer: Node2D = _layers[n]
		layer.visible = int(n) == _active


func _restyle() -> void:
	if _palette == null:
		return
	var fill: Color = _palette.get_color(&"steel_700", &"Palette")
	fill.a = 0.55
	for n: Variant in _layers.keys():
		var layer: Node2D = _layers[n]
		var room: Polygon2D = layer.get_node_or_null("Room")
		if room != null:
			room.color = fill


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var mb := event as InputEventMouseButton
		ping_at(mb.position)
