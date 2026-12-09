class_name FloorStack
extends Node2D

signal floors_rebuilt(count: int)
signal active_floor_changed(floor_number: int)

var _palette: Theme
var _floors: Dictionary = {}
var _active: int = 0
var _root: Node2D


func _init(palette: Theme = null) -> void:
	_palette = palette
	_root = Node2D.new()
	_root.name = "Slabs"
	add_child(_root)


func configure(palette: Theme) -> void:
	_palette = palette
	_restyle()


func apply_snapshot_floors(floors: Array) -> void:
	for child in _root.get_children():
		_root.remove_child(child)
		child.queue_free()
	_floors.clear()
	for entry: Variant in floors:
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		var num := int(entry.get("number", entry.get("floor", 0)))
		var group := Node2D.new()
		group.name = "Floor_%d" % num
		group.set_meta("floor_number", num)
		group.set_meta("label", str(entry.get("label", "Floor %d" % num)))
		group.position = Vector2(0, -float(num) * 48.0)
		var slab := Polygon2D.new()
		slab.name = "Slab"
		slab.polygon = PackedVector2Array([
			Vector2(-80, 20), Vector2(80, 20), Vector2(100, -10), Vector2(-60, -10)
		])
		group.add_child(slab)
		_root.add_child(group)
		_floors[num] = group
	if not _floors.is_empty() and not _floors.has(_active):
		var keys: Array = _floors.keys()
		keys.sort()
		_active = int(keys[0])
	_restyle()
	floors_rebuilt.emit(_floors.size())
	active_floor_changed.emit(_active)


func floor_count() -> int:
	return _floors.size()


func has_floor(floor_number: int) -> bool:
	return _floors.has(floor_number)


func get_floor_node(floor_number: int) -> Node2D:
	return _floors.get(floor_number, null)


func set_active_floor(floor_number: int) -> bool:
	if not _floors.has(floor_number):
		return false
	_active = floor_number
	_restyle()
	active_floor_changed.emit(_active)
	return true


func get_active_floor() -> int:
	return _active


func floor_numbers() -> Array[int]:
	var nums: Array[int] = []
	for k: Variant in _floors.keys():
		nums.append(int(k))
	nums.sort()
	return nums


func _restyle() -> void:
	if _palette == null:
		return
	for num: Variant in _floors.keys():
		var n := int(num)
		var group: Node2D = _floors[n]
		var slab: Polygon2D = group.get_node_or_null("Slab")
		if slab == null:
			continue
		var token := &"steel_700"
		if n == _active:
			token = &"steel_500"
		elif n > _active:
			token = &"fog"
		else:
			token = &"ink"
		var c: Color = _palette.get_color(token, &"Palette")
		if n > _active:
			c.a = 0.25
		elif n < _active:
			c.a = 0.55
		else:
			c.a = 1.0
		slab.color = c
