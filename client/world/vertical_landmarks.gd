class_name VerticalLandmarks
extends Node2D

var _palette: Theme
var _stairs: Dictionary = {}
var _elevators: Dictionary = {}
var _phase: float = 0.0


func _init(palette: Theme = null) -> void:
	_palette = palette
	set_process(true)


func configure(palette: Theme) -> void:
	_palette = palette
	_restyle()


func clear_landmarks() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_stairs.clear()
	_elevators.clear()


func add_stairs(id: String, world_pos: Vector2, label: String = "Stairs") -> void:
	var node := _make_marker(id, world_pos, label, &"warn")
	node.set_meta("kind", "stairs")
	_stairs[id] = node


func add_elevator(id: String, world_pos: Vector2, floor_number: int = 0) -> void:
	var node := _make_marker(id, world_pos, "Elevator", &"blue_team")
	node.set_meta("kind", "elevator")
	node.set_meta("floor_number", floor_number)
	var car := Label.new()
	car.name = "Car"
	car.text = str(floor_number)
	car.position = Vector2(-6, -28)
	node.add_child(car)
	_elevators[id] = node
	_restyle()


func set_elevator_floor(id: String, floor_number: int) -> void:
	if not _elevators.has(id):
		return
	var node: Node2D = _elevators[id]
	node.set_meta("floor_number", floor_number)
	var car: Label = node.get_node_or_null("Car")
	if car != null:
		car.text = str(floor_number)


func stairs_count() -> int:
	return _stairs.size()


func elevator_count() -> int:
	return _elevators.size()


func get_elevator_floor(id: String) -> int:
	if not _elevators.has(id):
		return 0
	return int(_elevators[id].get_meta("floor_number", 0))


func _process(delta: float) -> void:
	_phase += delta * 2.5
	var pulse: float = 0.55 + 0.45 * abs(sin(_phase))
	for id: Variant in _elevators.keys():
		var node: Node2D = _elevators[id]
		var glow: Polygon2D = node.get_node_or_null("Glow")
		if glow != null and _palette != null:
			var c: Color = _palette.get_color(&"blue_team", &"Palette")
			c.a = pulse
			glow.color = c


func _make_marker(id: String, world_pos: Vector2, label: String, token: StringName) -> Node2D:
	var node := Node2D.new()
	node.name = id
	node.position = world_pos
	var glow := Polygon2D.new()
	glow.name = "Glow"
	glow.polygon = PackedVector2Array([
		Vector2(-10, 10), Vector2(10, 10), Vector2(10, -10), Vector2(-10, -10)
	])
	node.add_child(glow)
	var icon := Polygon2D.new()
	icon.name = "Icon"
	icon.polygon = PackedVector2Array([
		Vector2(-6, 6), Vector2(6, 6), Vector2(6, -6), Vector2(-6, -6)
	])
	node.add_child(icon)
	var floating := Label.new()
	floating.name = "Label"
	floating.text = label
	floating.position = Vector2(-20, -40)
	node.add_child(floating)
	add_child(node)
	if _palette != null:
		var c: Color = _palette.get_color(token, &"Palette")
		glow.color = c
		icon.color = c
		floating.add_theme_color_override(&"font_color", _palette.get_color(&"text", &"Palette"))
	return node


func _restyle() -> void:
	if _palette == null:
		return
	for id: Variant in _stairs.keys():
		var node: Node2D = _stairs[id]
		var glow: Polygon2D = node.get_node_or_null("Glow")
		if glow != null:
			glow.color = _palette.get_color(&"warn", &"Palette")
	for id: Variant in _elevators.keys():
		var node: Node2D = _elevators[id]
		var car: Label = node.get_node_or_null("Car")
		if car != null:
			car.add_theme_color_override(&"font_color", _palette.get_color(&"blue_team", &"Palette"))
